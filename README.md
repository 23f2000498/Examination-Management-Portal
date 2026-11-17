Examination Management Portal (EMP)
🎓 Examination Management Portal
A web-based application designed to simplify examination management. The platform enables administrators to manage courses, examinations, examiners, and evaluation rubrics; examiners to create examination slots and evaluate students; and students to discover examinations, book slots, and view published results.

Python · Flask · SQLite · Bootstrap
📖 Project Overview
The Examination Management Portal (EMP) is a centralized platform for managing the examination process. It provides role-based access for three types of users: Admin, Examiner, and Student.

The system supports the examination workflow from course and examination setup to slot booking, evaluation, and result publication.
✨ Key Features
👨‍💼 Admin Portal
- Admin dashboard
- Add, view, edit, and delete courses
- Create, update, view, and delete examinations
- Assign examiners to examinations
- Approve examiner registrations
- Deactivate and reactivate examiner accounts
- Create, edit, view, and delete evaluation rubrics
- View students and their allocated examination/booking information
🧑‍🏫 Examiner Portal
- Examiner registration with admin approval
- View assigned examinations
- Create examination slots within the allowed time window
- Edit and delete eligible slots
- View slots and booked students
- Evaluate students using examination rubrics
- Add marks and remarks for each rubric
- Publish completed evaluations
🧑‍🎓 Student Portal
- Student registration and login
- Browse active examinations
- View available examination slots
- Book an available slot
- View booking history and booking status
- Cancel an eligible booking
- Update profile details
- View published results and rubric-wise feedback
🛠 Technology Stack
Backend
- Python
- Flask
- Flask-SQLAlchemy / SQLAlchemy
- Flask-Login
- Werkzeug Security
Frontend
- HTML5
- CSS3
- Bootstrap 5
- Jinja2 Templates
Database
- SQLite
Development Tools
- Visual Studio Code
- Git / GitHub (if used for version control)
🗄 Database Schema
The application uses eight main database tables. Tables are created programmatically through SQLAlchemy.
USER
Field	Type	Description
id	Integer (PK)	Unique user ID
name	String	User's name
email	String (Unique)	Login email
password_hash	String	Hashed password
role	String	Admin, Examiner, or Student
department	String	Department, if applicable
contact	String	Contact information
is_approved	Boolean	Examiner approval status
is_active	Boolean	Account active status


COURSE
Field	Type	Description
id	Integer (PK)	Unique course ID
code	String (Unique)	Course code
name	String	Course name
description	Text	Course description
status	String	Course status


EXAMINATION
Field	Type	Description
id	Integer (PK)	Unique examination ID
Course_id	Integer (FK)	Reference to COURSE
examiner_id	Integer (FK)	Assigned examiner
name	String	Examination name
exam_type	String	Type of examination
duration	Integer	Duration
maximum_marks	Integer	Maximum marks
slot_creation_start	DateTime	Slot creation opening time
slot_creation_end	DateTime	Slot creation closing time
booking_start	DateTime	Booking opening time
booking_end	DateTime	Booking closing time
status	String	Examination status


RUBRICS
Field	Type	Description
id	Integer (PK)	Unique rubric ID
examination_id	Integer (FK)	Reference to EXAMINATION
creation_name	String	Rubric/criterion name
maximum_marks	Integer	Maximum marks for criterion
weightage	Float	Criterion weightage
description	Text	Criterion description


SLOT
Field	Type	Description
id	Integer (PK)	Unique slot ID
examination_id	Integer (FK)	Reference to EXAMINATION
examiner_id	Integer (FK)	Examiner who created the slot
slot_date	Date	Slot date
start_time	Time	Slot start time
end_time	Time	Slot end time
maximum_capacity	Integer	Total seat capacity
available_seats	Integer	Remaining seats
status	String	Available or Full


BOOKING
Field	Type	Description
id	Integer (PK)	Unique booking ID
student_id	Integer (FK)	Reference to USER (Student)
slot_id	Integer (FK)	Reference to SLOT
booking_date	DateTime	Booking creation date and time
status	String	Booking status


EVALUATION
Field	Type	Description
id	Integer (PK)	Unique evaluation ID
booking_id	Integer (FK)	Reference to BOOKING
examiner_id	Integer (FK)	Examiner who evaluates
total_marks	Integer	Total marks awarded
remarks	Text	Overall remarks
is_published	Boolean	Result publication status
evaluated_at	DateTime	Evaluation date and time


EVALUATION_DETAIL
Field	Type	Description
id	Integer (PK)	Unique detail ID
evaluation_id	Integer (FK)	Reference to EVALUATION
rubrics_id	Integer (FK)	Reference to RUBRICS
marks_obtained	Integer	Marks for the criterion
remarks	Text	Criterion-wise remarks


🔗 Entity Relationship
COURSE (1) ──────< EXAMINATION (N)
USER (Examiner) (1) ──────< EXAMINATION (N)
EXAMINATION (1) ──────< RUBRICS (N)
EXAMINATION (1) ──────< SLOT (N)
USER (Examiner) (1) ──────< SLOT (N)
USER (Student) (1) ──────< BOOKING (N)
SLOT (1) ──────< BOOKING (N)
BOOKING (1) ────── 0..1 EVALUATION
USER (Examiner) (1) ──────< EVALUATION (N)
EVALUATION (1) ──────< EVALUATION_DETAIL (N)
RUBRICS (1) ──────< EVALUATION_DETAIL (N)
Note: USER stores all three roles. The role field distinguishes Admin, Examiner, and Student accounts. A booking refers to an examination through its related slot, so BOOKING does not store a separate examination_id.
📡 Application Routes
The following are the main implemented route groups and endpoints.
Authentication
Method	Endpoint
GET/POST	/login
GET/POST	/register
GET	/logout


Admin Routes
Method	Endpoint
GET	/admin/dashboard
GET/POST	/admin/courses
GET/POST	/admin/courses/edit/<course_id>
POST	/admin/courses/delete/<course_id>
GET/POST	/admin/examinations
GET/POST	/admin/examinations/edit/<exam_id>
POST	/admin/examinations/delete/<exam_id>
GET	/admin/examiners
POST	Examiner approve/deactivate/reactivate actions
GET/POST	/admin/rubrics
GET/POST	/admin/rubrics/edit/<rubric_id>
POST	/admin/rubrics/delete/<rubric_id>
GET	/admin/students


Examiner Routes
Method	Endpoint
GET	/examiner/dashboard
GET/POST	/examiner/slots
GET/POST	/examiner/slots/edit/<slot_id>
POST	/examiner/slots/delete/<slot_id>
GET	/examiner/bookings
GET/POST	/examiner/evaluate/<booking_id>
GET	/examiner/evaluations
POST	Evaluation publish action


Student Routes
Method	Endpoint
GET	/student/dashboard
GET	/student/examination/<exam_id>/slots
POST	/student/slots/book/<slot_id>
GET	/student/booking
POST	/student/booking/cancel/<booking_id>
GET/POST	/student/profile
GET	/student/results


📂 Project Structure
Examination-Management-Portal/
│
├── app.py
├── models.py
├── instance/                  # If the SQLite database is stored here
│   └── exam.db
│
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   ├── admin_dashboard.html
│   ├── examiner_dashboard.html
│   ├── student_dashboard.html
│   └── ...                    # Other HTML templates
│
├── static/                    # CSS and static assets, if used
│
├── README.md
└── requirements.txt           # If maintained in the project
🚀 Installation and Run
1. Open the project folder in a terminal or VS Code.
2. Create and activate a virtual environment:
   python -m venv venv
   venv\Scripts\activate
3. Install the required packages:
   pip install Flask Flask-SQLAlchemy Flask-Login
4. Set a private Flask secret key in the environment:
   $env:SECRET_KEY = "your-generated-secret-key"
   Generate a key with:
   python -c "import secrets; print(secrets.token_hex(32))"
5. Start the application:
   python app.py
6. Open the local URL printed in the terminal, usually http://127.0.0.1:5000/.
✅ Important Validation
- Examiner accounts require Admin approval before accessing the examiner dashboard.
- Students can book only during the configured booking window.
- A student cannot maintain duplicate active bookings for the same examination.
- Slot capacity is updated when bookings are created or cancelled.
- Slot creation and editing are restricted by the examination's configured time window.
- Marks are validated against rubric limits and the examination's maximum marks.
- Students can view results only after the examiner publishes the evaluation.
👨‍💻 Author
- Name: Vijyansh Pandey
- Roll Number: 23f2000498
- Programme: IIT Madras BS in Data Science and Applications
- Student Email: 23f2000498@ds.study.iitm.ac.in


## Project Status

Final Submission - Examination Management Portal (EMP)

The project includes Admin, Examiner, and Student modules
with examination management, slot booking, evaluation,
and result publication functionality.