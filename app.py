from flask import Flask,  render_template, request, redirect, url_for, flash
from models import (db, User, Course, Examination, Rubrics, Slot, Booking, Evaluation, EvaluationDetail)
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, login_required, current_user, logout_user
from datetime import datetime
import os



app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///exam.db'
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

with app.app_context():
    db.create_all()
    admin = User.query.filter_by(role="admin").first()
    if admin is None:
        admin= User(
            name = "admin",
            email = "admin@emp.com",
            password_hash = generate_password_hash("admin123"),
            role = "admin",
            is_approved = True
        )
        db.session.add(admin)
        db.session.commit()



@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method ==  "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            if user.is_approved and user.is_active:
                login_user(user)
                flash("Logged in successfully", "success")
                if user.role == "admin":
                    return redirect(url_for("admin_dashboard"))
                elif user.role == "examiner":
                    return redirect(url_for("examiner_dashboard"))
                else:
                    return redirect(url_for("student_dashboard"))
            else:
                flash("Your account is not approved yet.", "warning")
        else:
            flash("Invalid email or password", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"] 
        contact = request.form["contact"]
        department = request.form["department"]

        if role not in ["student", "examiner"]:
            flash("Invalid role selected", "danger")
            return render_template("register.html")

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Email is already registered", "danger")
            return render_template("register.html")

        new_user = User(
            name=name,
            email=email,
            password_hash = generate_password_hash(password),
            role = role if role == "examiner" else "student",
            contact = contact,
            department = department,
            is_approved = True if role == "student" else False  # Auto-approve students, require approval for examiners
        )
        db.session.add(new_user)
        db.session.commit()
        if role == "student":
            flash("Registration successful! You can now log in.", "success")
        else:
            flash("Registration successful! Please wait for admin approval.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))
    return render_template("admin_dashboard.html")

@app.route("/examiner/dashboard")
@login_required
def examiner_dashboard():
    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))
    return render_template("examiner_dashboard.html")

@app.route("/student/dashboard")
@login_required

def student_dashboard():

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examinations = Examination.query.filter_by(status = "active").all()

    

    return render_template("student_dashboard.html", examinations = examinations)

@app.route("/student/booking")
@login_required

def my_booking():

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    bookings = Booking.query.filter_by(student_id = current_user.id).order_by(Booking.booking_date.desc()).all()

    return render_template("my_bookings.html", bookings = bookings)

@app.route("/student/booking/cancel/<int:booking_id>", methods = ["POST"])
@login_required

def cancel_booking(booking_id):

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    booking = db.session.get(Booking, booking_id)

    if booking is None or booking.student_id != current_user.id:
        flash("Booking not found or access denied", "danger")
        return redirect(url_for("my_booking"))

    if booking.status != "Booked":
        flash("This booking is already cancelled or unavialable", "danger")
        return redirect(url_for("my_booking"))

    examination = booking.slot.examination
    current_time = datetime.now()

    if current_time > examination.booking_end:
        flash("Booking cancellation deadline has passed", "danger")
        return redirect(url_for("my_booking"))

    slot = booking.slot

    booking.status = "Cancelled"

    slot.available_seats += 1

    if slot.available_seats > 0:
        slot.status = "Available"

    db.session.commit()

    flash("Booking cancelled successfully", "success")
    return redirect(url_for("my_booking"))

@app.route("/student/examination/<int:exam_id>/slots")
@login_required

def view_available_slots(exam_id):

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examination = db.session.get(Examination, exam_id)

    if examination is None or examination.status != "active":
        flash("Examination not found", "danger")
        return redirect(url_for("student_dashboard"))

    slots = Slot.query.filter_by(examination_id = exam_id, status = "Available").filter(Slot.available_seats > 0).order_by(Slot.slot_date, Slot.start_time).all()

    existing_booking = Booking.query.join(Slot).filter(Booking.student_id == current_user.id, Booking.status == "Booked", Slot.examination_id == exam_id).first()
    return render_template("available_slots.html", examination = examination, slots = slots, existing_booking = existing_booking)


@app.route("/student/slots/book/<int:slot_id>", methods=["POST"])
@login_required

def book_slot(slot_id):

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    slot = db.session.get(Slot, slot_id)

    if slot is None:
        flash("Slot not found.", "danger")
        return redirect(url_for("student_dashboard"))

    examination = slot.examination

    if examination.status != "active":
        flash("This examination is not active.", "danger")
        return redirect(url_for("student_dashboard"))

    current_time = datetime.now()

    if current_time < examination.booking_start or current_time > examination.booking_end:
        flash("Booking is not allowed at this time.", "danger")
        return redirect(url_for("view_available_slots", exam_id=slot.examination_id))

    slot_datetime = datetime.combine(slot.slot_date, slot.end_time)

    if slot_datetime <= current_time:
        flash("This slot has already passed.", "danger")
        return redirect(url_for("view_available_slots", exam_id=slot.examination_id))

    if slot.status != "Available" or slot.available_seats <= 0:
        flash("This slot is full or unavailable.", "danger")
        return redirect(url_for("view_available_slots", exam_id=slot.examination_id))

    existing_booking = Booking.query.join(Slot).filter(
        Booking.student_id == current_user.id,
        Booking.status == "Booked",
        Slot.examination_id == slot.examination_id
    ).first()

    if existing_booking:
        flash("You already have an active booking for this examination.", "danger")
        return redirect(url_for("view_available_slots", exam_id=slot.examination_id))

    new_booking = Booking(
        student_id=current_user.id,
        slot_id=slot.id,
        status="Booked"
    )

    slot.available_seats -= 1

    if slot.available_seats == 0:
        slot.status = "Full"

    db.session.add(new_booking)
    db.session.commit()

    flash("Slot booked successfully!", "success")

    return redirect(url_for("view_available_slots", exam_id=slot.examination_id))

@app.route("/student/results")
@login_required

def student_results():

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    results = Evaluation.query.join(Booking).filter(Booking.student_id == current_user.id, Evaluation.is_published == True).order_by(Evaluation.evaluated_at.desc()).all()

    return render_template("student_results.html", results = results)

@app.route("/admin/courses", methods = ["GET", "POST"])
@login_required
def manage_courses():

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    

    if request.method == "POST":

        code = request.form["code"]
        name = request.form["name"]
        description = request.form["description"]

        

        existing_course = Course.query.filter_by(code=code).first()

        if existing_course:
            flash("Course code already exists", "danger")
        else:
            new_course = Course(
                code= request.form.get("code"),
                name=request.form.get("name"),
                description=request.form.get("description"),
                status="active"
            )

            db.session.add(new_course)
            db.session.commit()

            flash("Course added successfully", "success")

        return redirect(url_for("manage_courses"))
    courses = Course.query.all()

    return render_template("courses.html", courses=courses)

@app.route("/student/profile", methods = ["GET", "POST"])
@login_required

def student_profile():

    if current_user.role != "student":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        department = request.form.get("department", "").strip()
        contact = request.form.get("contact", "").strip()

        if not name or not email:
            flash("Name and email are required", "danger")
            return render_template("student_profile.html")

        existing_email = User.query.filter(User.email == email, User.id != current_user.id).first()

        if existing_email:
            flash("This email is already registered", "danger")
            return render_template("student_profile.html")

        current_user.name = name
        current_user.email = email
        current_user.department = department
        current_user.contact = contact

        db.session.commit()

        flash("Profile updated successfully", "success")
        return redirect(url_for("student_profile"))

    return render_template("student_profile.html")

@app.route("/admin/courses/edit/<int:course_id>", methods = ["GET", "POST"])
@login_required
def edit_course(course_id):

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    course = db.session.get(Course, course_id)

    if course is None:
        flash("Course not found", "danger")
        return redirect(url_for("manage_courses"))

    if request.method == "POST":


        code = request.form["code"]
        name = request.form["name"]
        description = request.form["description"]

        existing_course = Course.query.filter(
            Course.code == code,
            Course.id != course_id
        ).first()

        if existing_course:
            flash("Course code already exists", "danger")
        else:
            course.code = code
            course.name = name
            course.description = description

            db.session.commit()

            flash("Course updated successfully", "success")
            return redirect(url_for("manage_courses"))

    return render_template("edit_course.html", course = course)

@app.route("/admin/courses/delete/<int:course_id>", methods = ["POST"])
@login_required
def delete_course(course_id):

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    course = db.session.get(Course, course_id)

    if course is None:
        flash("Course not found", "danger")
        return redirect(url_for("manage_courses"))

    if course.examinations:
        flash("Cannot delete course because examination are associated with it.", "danger")
        return redirect(url_for("manage_courses"))

    db.session.delete(course)
    db.session.commit()

    flash("Course deleted successfully", "success")
    return redirect(url_for("manage_courses"))


@app.route("/admin/examinations", methods = ["GET", "POST"])
@login_required
def manage_examinations():

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":

        course_id = request.form.get("course_id")
        name = request.form.get("name")
        exam_type = request.form.get("exam_type")
        duration = request.form.get("duration")
        maximum_marks = request.form.get("maximum_marks")
        examiner_id = request.form.get("examiner_id")

        slot_creation_start = request.form.get("slot_creation_start")
        slot_creation_end = request.form.get("slot_creation_end")
        booking_start = request.form.get("booking_start")
        booking_end = request.form.get("booking_end")

        course = db.session.get(Course, int(course_id)) if course_id and course_id.isdigit() else None

        if course is None:
            flash("Please select a valid course.", "danger")
            return redirect(url_for("manage_examinations"))

        examiner = None

        if examiner_id:
            examiner = db.session.get(User, int(examiner_id)) if examiner_id.isdigit() else None

            if examiner is None or examiner.role != "examiner" or not examiner.is_approved or not examiner.is_active:
                flash("Please select a valid approved examiner", "danger")
                return redirect(url_for("manage_examinations"))

        try:
            duration = int(duration)
            maximum_marks = int(maximum_marks)

            slot_creation_start = datetime.strptime(slot_creation_start, "%Y-%m-%dT%H:%M")
            slot_creation_end = datetime.strptime(slot_creation_end, "%Y-%m-%dT%H:%M")
            booking_start = datetime.strptime(booking_start, "%Y-%m-%dT%H:%M")
            booking_end = datetime.strptime(booking_end, "%Y-%m-%dT%H:%M")

        except (ValueError, TypeError):
            flash("Please enetr valid examination details.", "danger")
            return redirect(url_for("manage_examinations"))

        if duration <= 0 or maximum_marks <= 0:
            flash("Duration and maximum marks must be greater than zero.", "danger")
            return redirect(url_for("manage_examinations"))

        if slot_creation_start >= slot_creation_end:
            flash("Slot creation end must be after itrs start.", "danger")
            return redirect(url_for("manage_examinations"))

        if booking_start >= booking_end:
            flash("Booking end must be after its start.", "danger")
            return redirect(url_for("manage_examinations"))

        new_examination = Examination(
            Course_id = course.id,
            examiner_id = examiner.id if examiner else None,
            name = name,
            exam_type = exam_type,
            duration = duration,
            maximum_marks = maximum_marks,
            slot_creation_start = slot_creation_start,
            slot_creation_end = slot_creation_end,
            booking_start = booking_start,
            booking_end = booking_end,
            status = "active"
        )

        db.session.add(new_examination)
        db.session.commit()

        flash("Examination added successfully.", "success")
        return redirect(url_for("manage_examinations"))

    courses = Course.query.filter_by(status = "active").all()
    examiners = User.query.filter_by(role = "examiner", is_approved = True, is_active = True).all()

    examinations = Examination.query.order_by(Examination.id.desc()).all()

    return render_template("examinations.html", courses = courses, examinations = examinations, examiners = examiners)

@app.route("/admin/examinations/edit/<int:exam_id>", methods = ["GET", "POST"])
@login_required
def edit_examination(exam_id):

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examination = db.session.get(Examination, exam_id)

    if examination is None:
        flash("Examination not found", "danger")
        return redirect(url_for("manage_examinations"))

    if request.method == "POST":

        name = request.form.get("name")
        exam_type = request.form.get("exam_type")
        duration = request.form.get("duration")
        maximum_marks = request.form.get("maximum_marks")

        if not name or not exam_type:
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("edit_examination", exam_id = exam_id))

        try:
            duration = int(duration)
            maximum_marks = int(maximum_marks)

        except (ValueError, TypeError):
            flash("Please enter valid numbers.", "danger")
            return redirect(url_for("edit_examination", exam_id = exam_id))

        if duration <= 0 or maximum_marks <= 0:
            flash("Duration and marks must be greater than zero.", "danger")
            return redirect(url_for("edit_examination", exam_id = exam_id))

        examination.name = name
        examination.exam_type = exam_type
        examination.duration = duration
        examination.maximum_marks = maximum_marks

        db.session.commit()

        flash("Examination updated successfully.", "success")
        return redirect(url_for("manage_examinations"))

    return render_template("edit_examination.html", examination = examination)

@app.route("/admin/examinations/delete/<int:exam_id>", methods = ["POST"])
@login_required

def delete_examination(exam_id):
    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examination = db.session.get(Examination, exam_id)

    if examination is None:
        flash("Examination not found", "danger")
        return redirect(url_for("manage_examinations"))

    if examination.slots:
        flash("Cannot delete this examination because slots already exist.", "danger")
        return redirect(url_for("manage_examinations"))

    db.session.delete(examination)
    db.session.commit()

    flash("Examination deleted successfully.", "success")
    return redirect(url_for("manage_examinations"))
    
@app.route("/admin/examiners")
@login_required

def manage_examiners():
    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examiners = User.query.filter_by(role = "examiner").order_by(User.id.desc()).all()

    return render_template("examiners.html", examiners = examiners)


@app.route("/admin/examiners/approve/<int:examiner_id>", methods = ["POST"])
@login_required

def approve_examiner(examiner_id):
    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examiner = db.session.get(User, examiner_id)

    if examiner is None or examiner.role != "examiner":
        flash("Examiner not found", "danger")
        return redirect(url_for("manage_examiners"))

    examiner.is_approved = True
    examiner.is_active = True

    db.session.commit()

    flash("Examiner approved successfully", "success")
    return redirect(url_for("manage_examiners"))

@app.route("/admin/examiners/deactivate/<int:examiner_id>", methods = ["POST"])
@login_required

def deactivate_examiner(examiner_id):

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examiner = db.session.get(User, examiner_id)

    if examiner is None or examiner.role != "examiner":
        flash("Examiner not found", "danger")
        return redirect(url_for("manage_examiners"))

    examiner.is_active = False

    db.session.commit()

    flash("Examiner deactivated successfully", "success")
    return redirect(url_for("manage_examiners"))

@app.route("/admin/examiners/reactivate/<int:examiner_id>", methods = ["POST"])
@login_required

def reactivate_examiner(examiner_id):
    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    examiner = db.session.get(User, examiner_id)

    if examiner is None or examiner.role != "examiner":
        flash("Examiner not found", "danger")
        return redirect(url_for("manage_examiners"))

    examiner.is_active = True

    db.session.commit()

    flash("Examiner reactivated successfully", "success")
    return redirect(url_for("manage_examiners"))

@app.route("/admin/rubrics", methods = ["GET", "POST"])
@login_required

def manage_rubrics():

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":

        examination_id = request.form.get("examination_id")
        creation_name = request.form.get("creation_name")
        maximum_marks = request.form.get("maximum_marks")
        weightage = request.form.get("weightage")
        description = request.form.get("description")

        examination = db.session.get(Examination, int(examination_id)) if examination_id and examination_id.isdigit() else None

        if examination is None:
            flash("Please select a valid examination", "danger")
            return redirect(url_for("manage_rubrics"))

        if not creation_name:
            flash("Please enter rubric name", "danger")
            return redirect(url_for("manage_rubrics"))

        try:
            maximum_marks = int(maximum_marks)
            weightage = float(weightage)
        except (ValueError, TypeError):
            flash("Please enter valid marks and weightage", "danger")
            return redirect(url_for("manage_rubrics"))

        if maximum_marks <= 0 or weightage <= 0:
            flash("Marks and weightage must be greater than zero", "danger")
            return redirect(url_for("manage_rubrics"))

        new_rubric = Rubrics(
            examination_id = examination.id,
            creation_name = creation_name,
            maximum_marks = maximum_marks,
            weightage = weightage,
            description = description
        )

        db.session.add(new_rubric)
        db.session.commit()

        flash("Rubrics added successfully", "success")
        return redirect(url_for("manage_rubrics"))

    examinations = Examination.query.all()
    rubrics = Rubrics.query.order_by(Rubrics.id.desc()).all()

    return render_template("rubrics.html", examinations = examinations, rubrics = rubrics)


@app.route("/admin/rubrics/edit/<int:rubric_id>", methods = ["GET", "POST"])
@login_required

def edit_rubric(rubric_id):

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    rubric = db.session.get(Rubrics, rubric_id)

    if rubric is None:
        flash("Rubric not found", "danger")
        return redirect(url_for("manage_rubrics"))

    if request.method == "POST":

        creation_name = request.form.get("creation_name")
        maximum_marks = request.form.get("maximum_marks")
        weightage = request.form.get("weightage")
        description = request.form.get("description")

        if not creation_name:
            flash("Please enter rubric name", "danger")
            return redirect(url_for("edit_rubric", rubric_id = rubric.id))

        try:
            maximum_marks = int(maximum_marks)
            weightage = float(weightage)
        except (ValueError, TypeError):
            flash("Please enter valid marks and weightage", "danger")
            return redirect(url_for("edit_rubric", rubric_id = rubric.id))

        if maximum_marks <= 0 or weightage <= 0:
            flash("Marks and weightage must be greater than zero", "danger")
            return redirect(url_for("edit_rubric", rubric_id = rubric.id))

        rubric.creation_name = creation_name
        rubric.maximum_marks = maximum_marks
        rubric.weightage = weightage
        rubric.description = description

        db.session.commit()
        flash("Rubric updated successfully", "success")
        return redirect(url_for("manage_rubrics"))
    return render_template("edit_rubric.html", rubric = rubric)

@app.route("/admin/rubrics/delete/<int:rubric_id>", methods = ["POST"])
@login_required

def delete_rubric(rubric_id):

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    rubric = db.session.get(Rubrics, rubric_id)

    if rubric is None:
        flash("Rubric not found", "danger")
        return redirect(url_for("manage_rubrics"))

    evaluation_detail = EvaluationDetail.query.filter_by(rubrics_id = rubric.id).first()

    if evaluation_detail:
        flash("This rubric is already used in an evaluation and cannot be deleted", "danger")
        return redirect(url_for("manage_rubrics"))

    db.session.delete(rubric)
    db.session.commit()

    flash("Rubric deleted successfully", "success")
    return redirect(url_for("manage_rubrics"))

@app.route("/admin/students")
@login_required

def view_students():

    if current_user.role != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    students = User.query.filter_by(role = "student").order_by(User.name).all()

    return render_template("admin_students.html", students = students)

@app.route("/examiner/slots", methods = ["GET", "POST"])
@login_required

def manage_slots():

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":

        examination_id = request.form.get("examination_id")
        slot_date = request.form.get("slot_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        maximum_capacity = request.form.get("maximum_capacity")

        examination = db.session.get(Examination, int(examination_id)) if examination_id and examination_id.isdigit() else None

        if examination is None or examination.examiner_id != current_user.id:
            flash("Please select a valid assigned examination", "danger")
            return redirect(url_for("manage_slots"))

        try:
            slot_date = datetime.strptime(slot_date, "%Y-%m-%d").date()
            start_time = datetime.strptime(start_time, "%H:%M").time()
            end_time = datetime.strptime(end_time, "%H:%M").time()
            maximum_capacity = int(maximum_capacity)

        except (ValueError, TypeError):
            flash("Please enter valid slot deatils", "danger")
            return redirect(url_for("manage_slots"))

        if start_time >= end_time:
            flash("End time must be after start time", "danger")
            return redirect(url_for("manage_slots"))

        overlapping_slot = Slot.query.filter(Slot.examiner_id == current_user.id, Slot.slot_date == slot_date, Slot.start_time < end_time, Slot.end_time > start_time).first()

        if overlapping_slot:
            flash("You already have another slot during this time", "danger")
            return redirect(url_for("manage_slots"))

        if maximum_capacity <= 0:
            flash("Maximum capacity must be greater than zero", "danger")
            return redirect(url_for("manage_slots"))

        current_time = datetime.now()

        if current_time < examination.slot_creation_start or current_time > examination.slot_creation_end:
            flash("Slot creation is not allowed at this time.", "danger")
            return redirect(url_for("manage_slots"))

        if slot_date < current_time.date():
            flash("You cannot create slots for past dates.", "danger")
            return redirect(url_for("manage_slots"))

        if slot_date < examination.booking_start.date() or slot_date > examination.booking_end.date():
            flash("Slot date must be within the examination booking date range", "danger")
            return redirect(url_for("manage_slots"))

        new_slot = Slot(
            examination_id=examination.id,
            examiner_id=current_user.id,
            slot_date=slot_date,
            start_time=start_time,
            end_time=end_time,
            maximum_capacity=maximum_capacity,
            available_seats=maximum_capacity,
            status="Available"
        )

        db.session.add(new_slot)
        db.session.commit()

        flash("Slot created successfully", "success")
        return redirect(url_for("manage_slots"))

    examinations = Examination.query.filter_by(examiner_id = current_user.id, status = "active").all()

    slots = Slot.query.filter_by(examiner_id = current_user.id).order_by(Slot.slot_date.desc()).all()

    return render_template("manage_slots.html", examinations = examinations, slots = slots)

@app.route("/examiner/slots/edit/<int:slot_id>", methods = ["GET", "POST"])
@login_required

def edit_slot(slot_id):

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    slot = db.session.get(Slot, slot_id)

    if slot is None or slot.examiner_id != current_user.id:
        flash("Slot not found or access denied", "danger")
        return redirect(url_for("manage_slots"))

    if request.method == "POST":

        slot_date = request.form.get("slot_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        maximum_capacity = request.form.get("maximum_capacity")

        try:
            slot_date = datetime.strptime(slot_date, "%Y-%m-%d").date()
            start_time = datetime.strptime(start_time, "%H:%M").time()
            end_time = datetime.strptime(end_time, "%H:%M").time()
            maximum_capacity = int(maximum_capacity)

        except (ValueError, TypeError):
            flash("Please enter valid slot details", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        if start_time >= end_time:
            flash("End time must be after start time", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        if maximum_capacity <= 0:
            flash("Maximum capacity must be greater than zero", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        current_time = datetime.now()
        examination = slot.examination

        if current_time < examination.slot_creation_start or current_time > examination.slot_creation_end:
            flash("Slot editing is not allowed at this time.", "danger")
            return redirect(url_for("manage_slots"))

        if slot_date < current_time.date():
            flash("You cannot set a past slot date.", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        if slot_date < examination.booking_start.date() or slot_date > examination.booking_end.date():
            flash("Slot date must be within the examination booking date range.", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        overlapping_slot = Slot.query.filter(
            Slot.examiner_id == current_user.id,
            Slot.slot_date == slot_date,
            Slot.start_time < end_time,
            Slot.end_time > start_time,
            Slot.id != slot.id
        ).first()

        if overlapping_slot:
            flash("You already have another slot during this time.", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        booked_count = Booking.query.filter_by(
            slot_id=slot.id,
            status="Booked"
        ).count()

        if maximum_capacity < booked_count:
            flash("Capacity cannot be less than the number of active bookings.", "danger")
            return redirect(url_for("edit_slot", slot_id=slot.id))

        slot.slot_date = slot_date
        slot.start_time = start_time
        slot.end_time = end_time
        slot.maximum_capacity = maximum_capacity
        slot.available_seats = maximum_capacity - booked_count

        if slot.available_seats == 0:
            slot.status = "Full"
        else:
            slot.status = "Available"

        db.session.commit()

        flash("Slot updated successfully.", "success")
        return redirect(url_for("manage_slots"))

    return render_template("edit_slot.html", slot=slot)

@app.route("/examiner/slots/delete/<int:slot_id>", methods=["POST"])
@login_required

def delete_slot(slot_id):

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    slot = db.session.get(Slot, slot_id)

    if slot is None or slot.examiner_id != current_user.id:
        flash("Slot not found or access denied", "danger")
        return redirect(url_for("manage_slots"))

    if slot.bookings:
        flash("This slot cannot be deleted because booking history exists.", "danger")
        return redirect(url_for("manage_slots"))

    db.session.delete(slot)
    db.session.commit()

    flash("Slot deleted successfully.", "success")
    return redirect(url_for("manage_slots"))

@app.route("/examiner/bookings")
@login_required

def examiner_bookings():

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    slots = Slot.query.filter_by(examiner_id = current_user.id).order_by(Slot.slot_date, Slot.start_time).all()

    return render_template("examiner_bookings.html", slots = slots)

@app.route("/examiner/evaluate/<int:booking_id>", methods = ["GET", "POST"])
@login_required

def evaluate_student(booking_id):

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    booking = db.session.get(Booking, booking_id)

    if booking is None:
        flash("Booking not found", "danger")
        return redirect(url_for("examiner_bookings"))

    if booking.slot.examiner_id != current_user.id:
        flash("You are not authorized to evaluate this student", "danger")
        return redirect(url_for("examiner_bookings"))

    if booking.status != "Booked":
        flash("Only active bookings can be evaluated", "warning")
        return redirect(url_for("examiner_bookings"))

    examination = booking.slot.examination

    rubrics = Rubrics.query.filter_by(examination_id = examination.id).order_by(Rubrics.id).all()

    if not rubrics:
        flash("No rubrics have been created for this examination", "warning")
        return redirect(url_for("examiner_bookings"))

    existing_evaluation = Evaluation.query.filter_by(booking_id = booking.id).first()

    if existing_evaluation:
        flash("This student has already been evaluated", "warning")
        return redirect(url_for("examiner_bookings"))

    if request.method == "POST":

        total_marks = 0
        evaluation_details = []

        for rubric in rubrics:
            marks_value = request.form.get(f"marks_{rubric.id}", "").strip()
            remarks = request.form.get(f"remarks_{rubric.id}", "").strip()

            try:
                marks = int(marks_value)

            except ValueError:
                flash(f"Enter valid marks for {rubric.creation_name}", "danger")
                return render_template("evaluate_student.html", booking = booking, rubrics = rubrics)

            if marks < 0 or marks > rubric.maximum_marks:
                flash(f"Marks for {rubric.creation_name} must be between 0 and {rubric.maximum_marks}", "danger")
                return render_template("evaluate_student.html", booking=booking, rubrics=rubrics)

            total_marks += marks

            evaluation_details.append({"rubric": rubric, "marks": marks, "remarks": remarks})

        if total_marks > examination.maximum_marks:
            flash("Total marks exceed the examination maximum marks", "danger")
            return render_template("evaluate_student.html", booking=booking, rubrics=rubrics)

        evaluation = Evaluation(
            booking_id=booking.id,
            examiner_id=current_user.id,
            total_marks=total_marks,
            remarks=request.form.get("overall_remarks", "").strip(),
            is_published=False
        )

        db.session.add(evaluation)
        db.session.flush()

        for detail in evaluation_details:
            evaluation_detail = EvaluationDetail(
                evaluation_id=evaluation.id,
                rubrics_id=detail["rubric"].id,
                marks_obtained=detail["marks"],
                remarks=detail["remarks"]
            )
            db.session.add(evaluation_detail)

        db.session.commit()

        flash("Student evaluation saved successfully", "success")
        return redirect(url_for("examiner_bookings"))

    return render_template("evaluate_student.html", booking=booking, rubrics=rubrics)

@app.route("/examiner/evaluations")
@login_required

def examiner_evaluations():

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    evaluations = Evaluation.query.filter_by(examiner_id = current_user.id).order_by(Evaluation.evaluated_at.desc()).all()

    return render_template("examiner_evaluations.html", evaluations = evaluations)

@app.route("/examiner/evaluation/publish/<int:evaluation_id>", methods = ["POST"])
@login_required

def publish_evaluation(evaluation_id):

    if current_user.role != "examiner":
        flash("Access denied", "danger")
        return redirect(url_for("home"))

    evaluation = db.session.get(Evaluation, evaluation_id)

    if evaluation is None:
        flash("Evaluation not found", "danger")
        return redirect(url_for("examiner_evaluations"))

    if evaluation.examiner_id != current_user.id:
        flash("This are not authorized to publish this result", "danger")
        return redirect(url_for("examiner_evaluations"))

    if evaluation.is_published:
        flash("This result is already published", "warning")
        return redirect(url_for("examiner_evaluations"))

    evaluation.is_published = True
    db.session.commit()

    flash("Result published successfully", "success")
    return redirect(url_for("examiner_evaluations"))

if __name__ == "__main__":
    app.run(debug=False)