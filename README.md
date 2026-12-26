## Technology Stack

- **Python:** Backend programming language.
- **Flask:** Lightweight Python web framework.
- **MySQL:** Relational database for storing user accounts, student information, marks, attendance, and notices.
- **HTML & CSS:** Frontend structure and styling.
- **Jinja2:** Dynamic HTML rendering using Flask templates.
- **Git & GitHub:** Version control and project management.

## Backend Concepts & Technical Learnings

Through this project, I gained practical experience with:

### 1. Flask Web Development
- Creating and configuring Flask applications.
- Handling routes and HTTP requests.
- Rendering dynamic HTML pages using Jinja2 templates.
- Passing data from Flask routes to HTML templates.
- Handling HTML form submissions.

### 2. Authentication and Authorization
- Implementing user registration and login.
- Managing different user roles (Teacher and Student).
- Implementing role-based access control.
- Managing user sessions.
- Restricting access to role-specific pages and functionalities.

### 3. Database Management
- Designing relational database tables.
- Understanding primary keys and foreign keys.
- Performing database CRUD operations.
- Connecting Flask applications with MySQL.
- Managing relationships between students, teachers, marks, attendance, and notices.

### 4. Dynamic Web Application Development
- Using Jinja2 template inheritance.
- Passing database records to frontend templates.
- Displaying dynamic student information.
- Processing forms and displaying validation messages.
- Creating role-specific dashboards.

### 5. Backend Security and Business Logic
- Restricting access based on user roles.
- Protecting student academic information.
- Preventing unauthorized modifications to marks and attendance.
- Validating user input.
- Enforcing application-level business rules.

## Installation and Setup

### 1. Clone the Repository
git clone YOUR_GITHUB_REPOSITORY_URL
cd student_management_system
### 2. Create a Virtual Environment
python -m venv student
### 3. Activate the Environment

**Windows:**
student\Scripts\activate
### 4. Install Dependencies
pip install -r requirements.txt
### 5. Configure the MySQL Database

- Create a MySQL database.
- Configure the database connection credentials in the application.
- Create the required database tables using the project's database setup.

### 6. Run the Application
Open the application in your browser:
http://127.0.0.1:5000/
## What I Learned
Developing this project strengthened my understanding of Python backend development using Flask.
I gained hands-on experience in building dynamic web applications, handling HTTP requests, processing HTML forms, rendering templates, managing user sessions, implementing role-based authorization, and performing database operations using MySQL.
Most importantly, I learned how to translate real-world requirements into application logic, enforce access restrictions, maintain data integrity, and build a structured server-side web application.
