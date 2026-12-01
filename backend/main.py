from flask_cors import CORS
from transformers import pipeline,AutoModelForCausalLM, AutoTokenizer
from flask import Flask, request, jsonify
from models import UserRequest, DocumentationType
from dataclasses import asdict
import json
import logging
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

app = Flask(__name__)
CORS(app)

# Load Flan-T5 (small version for laptops)
checkpoint = "HuggingFaceTB/SmolLM2-1.7B-Instruct"
device = "cpu" # for GPU usage or "cpu" for CPU usage
tokenizer = AutoTokenizer.from_pretrained(checkpoint)
# Set pad token to prevent attention mask issues
tokenizer.pad_token = tokenizer.eos_token
model = AutoModelForCausalLM.from_pretrained(checkpoint).to(device)
# Limit how many input tokens the model will attend to (short attention span)
# Set this to a small value so the model uses only the current prompt/context.
SHORT_CONTEXT_TOKENS = 512

comments_prompt_template = """
You are a code documentation assistant. Your task is to read the given program and add clear, concise comments that explain the purpose of each class, function, and important code block.

Program code:
{program_code}

STRICT RULES (must follow):
- DO NOT add comments for functions, classes, or symbols that are not present in the `Program code` input.
- DO NOT invent or reference any function/class names that do not appear verbatim in the input.
- Preserve every single line and ordering of the original code; only insert comments above or inline where appropriate.
- Begin output with exactly the line: "Commented Program:" and then output ONLY the code with comments.

Output requirements:
1) Only add comments above existing `def`/`class` blocks or above significant code blocks present in the input.
2) If the input contains no functions or classes, only add comments describing top-level code; do NOT fabricate functions.
3) Use the language's comment syntax (e.g., `#` for Python). Keep comments concise (1–3 lines per item).
4) If you must make an inference (e.g., a likely parameter meaning), annotate it with " (inferred)".

Validation note for the assistant generating this output:
After generating, ensure the commented program does NOT contain any `def` or `class` names that were not present in the original `Program code`. If such names appear, remove them before returning or regenerate.

Deliverable:
- Output EXACTLY the original program with only comments added to each function and explaning the function — nothing else.
"""

er_diagram_prompt_template = """
You are a database modeling assistant. Your task is to read the program specification and produce a clear, accurate ASCII Entity–Relationship (ER) diagram that captures entities, attributes, keys, relationships, cardinalities, constraints, and any necessary associative entities.

Program specification:
{program_code}

Requirements for the ASCII ER diagram output:
1) Output format:
   - Use plain ASCII characters only (no Unicode box-drawing).
   - Do NOT include explanations before or after the diagram.
   - Begin your answer with the single line: "ASCII ER Diagram:"
   - After that line, output ONLY the diagram.

2) Entity formatting:
   - Represent each entity as a box using plus/minus/pipe:
     +--------------------+
     | EntityName         |
     +--------------------+
     | PK: id             |
     | FK: other_id       |
     | name               |
     | created_at         |
     +--------------------+
   - **Name:** Use singular PascalCase, e.g., Customer, OrderItem.
   - **Attributes:** List PKs first, then FKs, then other attributes.
   - **Keys:** Prefix primary keys with "PK:" and foreign keys with "FK:".
   - **Optional attributes:** Append " (nullable)".
   - **Unique constraints:** Append " (unique)" where applicable.
   - **Derived attributes:** Append " (derived)" if computed.

3) Relationships:
   - Draw relationships with labeled connectors between entities:
     Customer            Order
     +--------+          +--------+
     |        |          |        |
     +--------+          +--------+
          |1                *|
          +------------------+
               "places"
   - Place cardinalities near endpoints:
     - Use "1" for one, "*" for many, "0..1" for optional one.
   - For many-to-many, create an associative entity (junction table) and show both 1..* sides.
   - Label each relationship line with a verb phrase in quotes (e.g., "places", "contains", "belongs to").

4) Advanced constraints and notes:
   - Indicate identifying vs. non-identifying relationships:
     - Identifying: child PK includes parent FK; draw the connector line as a solid line of dashes: ----
     - Non-identifying: child has separate PK; use dotted style with periods: .... (still ASCII; place between entities).
   - If cascading rules are specified, add a short note on the relationship label, e.g., "deletes (cascade)".
   - If there are subtype/supertype (inheritance) structures, use a triangle made of ASCII:
       Product
         /\
        /  \
   Physical  Digital
     - Show shared attributes in the supertype; special attributes in subtypes.

5) Normalization and corrections:
   - If the specification is ambiguous or violates normalization, make reasonable assumptions to achieve at least 3NF.
   - Create associative entities where needed (e.g., Order–Product -> OrderItem).
   - Avoid repeating groups; extract separate entities for multi-valued attributes (e.g., CustomerPhone).

6) Consistency rules:
   - Ensure all FK names match referenced PK names or clearly indicate the target (e.g., FK: customer_id -> Customer.id).
   - Reflect optionality using "0..1" at the appropriate relationship end.
   - Include data-type hints only if explicitly given in the specification (do not invent types).

7) Layout and readability:
   - Arrange entities to minimize crossing lines.
   - Keep relationship labels close to the connecting line.
   - Use consistent spacing; align cardinalities near entity borders.

8) Deliverable:
   - Only return the ASCII ER diagram preceded by the line "ASCII ER Diagram:".
   - Do not include commentary, steps, or explanations.

Example style guide (not to be duplicated verbatim; for style only):

ASCII ER Diagram:
+------------------+                 +------------------+
| Customer         |                 | Order            |
+------------------+                 +------------------+
| PK: id           |                 | PK: id           |
| name             |                 | FK: customer_id  -> Customer.id
| email (unique)   |                 | order_date       |
+------------------+                 | status           |
                                     +------------------+

      1                                 *
Customer +-----------------------------+ Order
            "places"

+------------------+                 +------------------+
| Product          |                 | OrderItem        |
+------------------+                 +------------------+
| PK: id           |                 | PK: id           |
| name             |                 | FK: order_id     -> Order.id
| sku (unique)     |                 | FK: product_id   -> Product.id
| price            |                 | quantity         |
+------------------+                 | unit_price       (derived)
                                     +------------------+

Order 1 +-----------------------------+ * OrderItem "contains"
Product 1 +---------------------------+ * OrderItem "references"
"""

flowchart_prompt_template = """
You are a program analysis assistant. Produce a precise ASCII flow chart that represents the control flow of the provided program code.

Program code:
{program_code}

STRICT INSTRUCTIONS:
- Output MUST begin with the single line: "ASCII Flow Chart:" followed immediately by the chart only.
- Do NOT include any explanatory prose, examples, or commentary outside the chart.
- Do NOT invent functions, decisions, or control paths that are not supported by the input; if you must infer something, mark it with " (inferred)".

REQUIRED SHAPE CONVENTIONS (ASCII only):
- Start/End: use parentheses: `( START )` and `( END )`.
- Process/Action: rectangular boxes using plus/minus/pipe.
  Example: `+------------------+\n| Do something     |\n+------------------+`
- Decision: diamond using slashes/backslashes and a label line for branches.
- Input/Output: parallelogram style using slashes.
- Connectors: use `-->` or `---` for arrows.

FLOW RULES (apply strictly):
1) Place `( START )` at the top and `( END )` at terminal points.
2) Represent each function or top-level block as a labeled box or sub-flow.
3) For decisions, show both outgoing branches and label them (e.g., `Yes`/`No`).
4) For loops, show the condition and a cycle arrow back to the loop head.
5) Represent function calls with a labeled box and a connector to the called sub-flow.

INFERENCE GUIDELINES:
- Do not fabricate nodes. If an entity, condition, or branch is not explicit but reasonably inferred (e.g., `x_id` implies an FK or reference), append ` (inferred)` to that label.
- Do not invent data types or example values.

PROCESS (how to extract flow):
A) Scan the program for explicit control structures (if/elif/else, for, while, try/except, function defs, returns).
B) Map each control structure to the corresponding box/decision/loop shapes.
C) Connect boxes in execution order, reflect nesting for sub-flows, and annotate inferred branches with ` (inferred)`.
D) Keep chart concise — omit trivial single-line statements unless they affect flow.

DELIVERABLE:
- Only return the ASCII flow chart preceded by the exact line `ASCII Flow Chart:`. No other text.
"""

@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"

@app.route("/generateDoc", methods=["POST"])
def generate_doc():
    logging.info("Received documentation generation request")
    data = request.get_json()
    
    # Simple validation/marshaling
    doc_type = data.get("documentation_type", "COMMENTS")
    try:
        doc_type = DocumentationType(doc_type)
    except ValueError:
        logging.warning(f"Invalid documentation type: {doc_type}, defaulting to COMMENTS")
        doc_type = DocumentationType.COMMENTS
    
    user_req = UserRequest(
        documentation_type=doc_type,
        program_code=data.get("program_code", "")
    )
    
    logging.info(f"Documentation type: {user_req.documentation_type.value}")
    logging.info(f"Program code length: {len(user_req.program_code)} characters")

    if user_req.documentation_type == DocumentationType.ERDIAGRAM:
        logging.info("Generating ER diagram")
        messages = [{"role" : "system", "content" : er_diagram_prompt_template.format(program_code=user_req.program_code)}]
        max_tokens = 500
    elif user_req.documentation_type == DocumentationType.COMMENTS:
        logging.info("Generating code comments")
        messages = [{"role" : "system", "content" : comments_prompt_template.format(program_code=user_req.program_code)}]
        max_tokens = 300
    elif user_req.documentation_type == DocumentationType.FLOWCHART:
         logging.info("Generating flowchart")
         messages = [{"role" : "system", "content" : flowchart_prompt_template.format(program_code=user_req.program_code)}]
         max_tokens = 500
    else:
        logging.info("Generating default documentation")
        messages = [{"role" : "system", "content" : "Provide helpful documentation."}]
        max_tokens = 200
   # Log the messages payload as JSON for debugging (use json.dumps, not Flask's jsonify)
    try:
        logging.info("Messages: %s", json.dumps(messages, ensure_ascii=False))
    except Exception:
        # Fallback to repr if messages contain non-serializable objects
        logging.info("Messages (repr): %s", repr(messages))
    logging.info(f"Max tokens set to: {max_tokens}")
    logging.info("Applying chat template to messages")
    input_text=tokenizer.apply_chat_template(messages, tokenize=False)
    
    logging.info("Encoding input text")
    inputs = tokenizer.encode(input_text, return_tensors="pt").to(device)
    logging.info(f"Input shape: {inputs.shape}")
    
    logging.info("Starting model generation")
    start_time = time.time()
    outputs = model.generate(inputs,
            attention_mask=(inputs != tokenizer.pad_token_id).long(),
            max_new_tokens=max_tokens,
            do_sample=True,
            use_cache=True)
    elapsed_time = time.time() - start_time
    logging.info(f"Model generation completed in {elapsed_time:.2f} seconds")
    logging.info(f"Output shape: {outputs.shape}")
    
    logging.info("Extracting generated tokens")
    generated_tokens = outputs[0][inputs.shape[-1]:]
    logging.info(f"Generated token count: {len(generated_tokens)}")
    
    logging.info("Decoding output")
    decoded_output = tokenizer.decode(generated_tokens, skip_special_tokens=True)
    logging.info(f"Decoded output length: {len(decoded_output)} characters")

    # Post-generation validation: only for COMMENTS type (skip ER diagrams and flowcharts)
    # ER diagrams don't contain def/class keywords, so validation is unnecessary
    import re

    def extract_def_names(code_str: str):
        # find function and class names in the provided code
        names = set()
        for m in re.finditer(r'^\s*(?:def|class)\s+(\w+)\s*\(', code_str, flags=re.MULTILINE):
            names.add(m.group(1))
        # also catch class definitions that may not use parentheses: 'class Name:'
        for m in re.finditer(r'^\s*class\s+(\w+)\s*:\s*', code_str, flags=re.MULTILINE):
            names.add(m.group(1))
        return names

    # Only validate if generating COMMENTS (not ER diagrams or flowcharts)
    if user_req.documentation_type == DocumentationType.COMMENTS:
        original_names = extract_def_names(user_req.program_code)
        output_names = extract_def_names(decoded_output)
        extra_names = output_names - original_names

        if extra_names:
            logging.warning(f"Detected extra function/class names in output: {extra_names}. Attempting one regeneration.")
            # Retry generation with an added strict instruction in the system message
            strict_msg = (
                "STRICT: Do NOT add comments for any function or class that is not present in the input. "
                "If you cannot comply, output the original code unchanged (but you may add comments only)."
            )
            # prepend a strict system message
            retry_messages = [
                {"role": "system", "content": strict_msg},
                {"role": "system", "content": messages[0]["content"]},
            ]
            input_text2 = tokenizer.apply_chat_template(retry_messages, tokenize=False)
            inputs2 = tokenizer.encode(input_text2, return_tensors="pt").to(device)
            start_time = time.time()
            outputs2 = model.generate(
                inputs2,
                attention_mask=(inputs2 != tokenizer.pad_token_id).long(),
                max_new_tokens=max_tokens,
                temperature=0.0,
                top_p=0.6,
                top_k=10,
                do_sample=False,
                use_cache=False
            )
            elapsed = time.time() - start_time
            logging.info(f"Retry generation completed in {elapsed:.2f}s")
            generated_tokens2 = outputs2[0][inputs2.shape[-1]:]
            decoded_output2 = tokenizer.decode(generated_tokens2, skip_special_tokens=True)
            output_names2 = extract_def_names(decoded_output2)
            extra2 = output_names2 - original_names
            if not extra2:
                logging.info("Regeneration succeeded without extra names")
                decoded_output = decoded_output2
            else:
                logging.error(f"Regeneration still produced extra names: {extra2}. Returning error response.")
                return jsonify({
                    "error": "Model produced comments for functions/classes not present in input after retry",
                    "extra_names": list(extra2),
                    "doc": decoded_output2
                }), 500

    logging.info("Documentation generation completed successfully")
    return jsonify({"doc" : decoded_output})
