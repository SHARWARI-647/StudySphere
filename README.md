

# StudySphere 🎓

**StudySphere** is a comprehensive web-based platform designed to transform the academic journey of engineering students. It bridges the gap between individual study and collaborative learning by connecting students for real-time peer support, AI-powered document intelligence, and interactive study tools.

---

## 👥 Team Information: Tech Trailblazers

* **College:** Yeshwantrao Chavan College of Engineering, Nagpur
* **Team Leader:** Sharwari Ajay Rahangdale
* **Team Members:** Tanvi Salve, Pranali Jadhao

---

## 🚀 Features

* **AI-Powered Note Summarization:** Uses Google Gemini and NLP to transform lengthy study materials into concise, accurate summaries.
* **Auto-Generated Quizzes:** Instantly creates practice quizzes from uploaded notes to test knowledge and identify gaps.
* **Virtual Pomodoro Study Rooms:** Join real-time, focused study sessions with peers to boost productivity.
* **Peer-to-Peer Doubt Solving:** A smart matching system that connects students with others who can help resolve academic queries instantly.
* **Gamification:** Earn "Knowledge Coins" and build a reputation by helping peers, making learning engaging.
* **Document Intelligence:** Supports processing of PDFs, DOCX, and image-based documents for seamless information extraction.

---

## 🛠️ Tech Stack

* **Frontend:** HTML5, CSS3, JavaScript, Bootstrap
* **Backend:** Python (Flask Framework)
* **Database:** MySQL / SQLite
* **AI/ML:** Google Gemini API, NLTK (Natural Language Toolkit)
* **Libraries:** PyPDF2, PyDocx (for document processing)

---

## 📂 Project Structure

```text
StudySphere/
├── static/                # Frontend assets
│   ├── css/               # Custom stylesheets (style.css)
│   ├── js/                # Client-side scripts (script.js)
│   └── images/            # UI icons and project assets
├── templates/             # Flask HTML templates
│   ├── index.html         # Landing page
│   ├── dashboard.html     # User workspace
│   ├── study_rooms.html   # Collaboration module
│   └── summaries.html     # AI output view
├── app.py                 # Main Flask application & API routes
├── database.db            # Local database file
├── requirements.txt       # Project dependencies
└── README.md              # Project documentation

```

---

## ⚙️ Installation & Setup

1. **Clone the Repository**
```bash
git clone https://github.com/SHARWARI-647/StudySphere.git
cd StudySphere

```


2. **Create a Virtual Environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

```


3. **Install Dependencies**
```bash
pip install -r requirements.txt

```


4. **Set Up API Keys**
Create a `.env` file in the root directory and add your Google Gemini API key:
```env
GEMINI_API_KEY=your_api_key_here

```


5. **Run the Application**
```bash
python app.py

```


Access the app at `http://127.0.0.1:5000`

---

## 🔮 Future Scope

* **AI-Powered Virtual Tutor:** 24/7 personalized tutoring using adaptive learning algorithms.
* **Mobile App Expansion:** Launching native iOS and Android versions for learning on-the-go.
* **Enterprise Scaling:** Integration with University Learning Management Systems (LMS).
* **Multi-Cloud Integration:** Expanding AI capabilities through diverse cloud services.

*Developed with ❤️ by Team Tech Trailblazers*
