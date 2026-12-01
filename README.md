
# 📝 AI-Powered Code Documenter

An AI-powered application that automates source code documentation using Large Language Models (LLMs). The application generates code comments, ER diagrams, and flowcharts through an interactive Flutter interface.

## ✨ Features

- Automatic code comment generation
- ASCII Entity-Relationship (ER) diagram generation
- ASCII flowchart generation
- Interactive Flutter user interface
- REST API integration
- Documentation-specific prompt engineering
- Function and class name validation
- Automatic regeneration when unexpected function or class names are detected
- Loading indicators and error handling
- Local AI model execution

## 🛠️ Tech Stack

### Frontend
- Flutter
- Dart
- Material UI
- HTTP and JSON

### Backend
- Python
- Flask
- Flask-CORS
- PyTorch
- Hugging Face Transformers

### AI Model
- SmolLM2-1.7B-Instruct

## 🧠 How It Works

1. The user enters a source code snippet.
2. The user selects the required documentation type.
3. The Flutter frontend sends an HTTP POST request to the Flask backend.
4. The backend selects the appropriate prompt template.
5. The SmolLM2 model generates the requested documentation.
6. For code comments, the backend checks for unexpected function and class names.
7. The generated documentation is returned to the frontend and displayed.

## 📐 System Architecture

User Input
    ↓
Flutter Frontend
    ↓
Flask REST API
    ↓
Prompt Engineering
    ↓
SmolLM2-1.7B-Instruct
    ↓
Output Validation (Code Comments)
    ↓
Generated Documentation

## 🎯 Project Objectives

- Reduce manual code documentation effort.
- Improve code readability and understanding.
- Automate the generation of technical documentation.
- Explore practical applications of Large Language Models.

## 📚 Learning Outcomes

- Full-stack AI application development
- LLM integration using Hugging Face Transformers
- Prompt engineering and output validation
- REST API development using Flask
- Flutter frontend development
- Frontend and backend integration

## 🔮 Future Enhancements

- Graphical ER diagrams and flowcharts
- Support for complete source code files
- Downloadable documentation
- GitHub repository integration
- Improved generation accuracy and performance
- Support for additional AI models

## 🚀 Installation and Setup

### Prerequisites

- Python
- Flutter SDK
- Dart
- Git

### Backend Setup

Navigate to the backend folder:

```bash
cd backend
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Start the Flask server:

```bash
python -m flask --app main run --port 5000
```

The AI model will be downloaded automatically on the first run if it is not already cached.

### Frontend Setup

Open a new terminal in the project's root directory.

Install Flutter dependencies:

```bash
flutter pub get
```

Run the application:

```bash
flutter run -d chrome
```

### Usage

1. Enter a source code snippet.
2. Select the documentation type.
3. Click Generate Docs.
4. View the AI-generated documentation.

