from flask import Flask, request, jsonify, render_template,url_for,redirect
from models import db, User,Student,Teacher,Subject,SubjectAssignment,Notice,Fees,Attendance,StudentSubject,Marks
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import re
from datetime import datetime

app = Flask(__name__)

app.config['SECRET_KEY'] = 'psecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:jntuhucej%40507@localhost/student_management'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login_page'

#--------User loader------------#
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

#---------Home page-----------#
@app.route('/',methods=['GET','POST'])
def home():
    return redirect('/login')


#---------------Route to Login Page----------#
@app.route('/login', methods=['GET', 'POST'])
def login_page():

    # ✅ Show login page
    if request.method == 'GET':
        return render_template("login.html")

    # ✅ Handle login API
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"message": "No JSON data received"}), 400

    username = data.get("username")
    password = data.get("password")

    user = User.query.filter_by(username=username).first()
    
    if user and check_password_hash(user.password, password):

        login_user(user)

        if user.role == "admin":
            redirect_url = "/admin_dashboard"
        elif user.role == "teacher":
            redirect_url = "/teacher_dashboard"
        else:
            redirect_url = "/student_dashboard"

        return jsonify({
            "status": "success",
            "redirect": redirect_url
        })
    else:
        return jsonify({"message": "Invalid username or password"}), 401

#-------------Dashboard----Page----------------#
@app.route('/admin_dashboard')
@login_required
def admin_dashboard():

    # 🔹 Counts
    total_students = Student.query.count()
    total_teachers = Teacher.query.count()
    total_subjects = Subject.query.count()

    # 🔹 Fees (only paid)
    total_fees = db.session.query(db.func.sum(Fees.amount)).filter(
        Fees.status == "paid"
    ).scalar()

    total_fees = total_fees or 0  # if None

    # 🔹 Recent Notices (limit 3)
    notices = Notice.query.order_by(Notice.created_at.desc()).limit(3).all()

    notice_data = []
    for n in notices:
        notice_data.append({
            "title": n.title,
            "message": n.message
        })

    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_teachers=total_teachers,
        total_subjects=total_subjects,
        total_fees=total_fees,
        notices=notice_data
    )

#-----------------------------------------------------------------Teacher dashboard--------------------------------------------#

#----------Mark attendence----------#
@app.route('/mark_attendance', methods=['GET', 'POST'])
@login_required
def mark_attendance():

    # 🔹 Get teacher using Flask-Login
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        return "Teacher not found"

    teacher_id = teacher.id

    # 🔹 Get subjects assigned to this teacher
    subjects = Subject.query.filter_by(teacher_id=teacher_id).all()

    students = []

    # =========================
    # ✅ GET REQUEST (Load Page)
    # =========================
    if request.method == 'GET':

        subject_id = request.args.get('subject_id')
        date = request.args.get('date')

        if subject_id:
            # 🔥 Correct JOIN (M:N relation)
            students = db.session.query(Student).join(StudentSubject).filter(
                StudentSubject.subject_id == subject_id
            ).all()

        return render_template(
            'mark_attendence.html',
            students=students,
            subjects=subjects
        )

    # =========================
    # ✅ POST REQUEST (Save Data)
    # =========================
    if request.method == 'POST':

        subject_id = request.form.get('subject_id')
        date_str = request.form.get('date')

        # Convert date
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except:
            return "Invalid date"

        # 🔥 Get students again (IMPORTANT)
        students = db.session.query(Student).join(StudentSubject).filter(
            StudentSubject.subject_id == subject_id
        ).all()

        # 🔴 Prevent duplicate attendance
        existing = Attendance.query.filter_by(
            subject_id=subject_id,
            date=date,
            teacher_id=teacher_id
        ).first()

        if not existing:
            for student in students:
                status = request.form.get(f'attendance_{student.id}')

                if status not in ['present', 'absent']:
                    status = 'absent'

                attendance = Attendance(
                    student_id=student.id,
                    subject_id=subject_id,
                    teacher_id=teacher_id,
                    date=date,
                    status=status
                )

                db.session.add(attendance)

            db.session.commit()

        # 🔁 Reload same page with students
        return render_template(
            'mark_attendence.html',
            students=students,
            subjects=subjects
        )
#---------Add Marks----------#
@app.route('/add_marks', methods=['GET', 'POST'])
@login_required
def add_marks():

    # 🔹 Get teacher
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        return "Teacher not found"

    # 🔹 Get subjects assigned to teacher
    subjects = db.session.query(Subject).join(SubjectAssignment).filter(
        SubjectAssignment.teacher_id == teacher.id
    ).all()

    students = []

    # =========================
    # ✅ GET → Load Students
    # =========================
    if request.method == 'GET':

        subject_id = request.args.get('subject_id')

        if subject_id:
            subject_id = int(subject_id)

            students = db.session.query(Student).join(StudentSubject).filter(
                StudentSubject.subject_id == subject_id
            ).all()

        return render_template(
            'add_marks.html',
            subjects=subjects,
            students=students
        )

    # =========================
    # ✅ POST → Save Marks
    # =========================
    if request.method == 'POST':

        print("POST REQUEST HIT")

        subject_id = request.form.get('subject_id')
        exam_type = request.form.get('exam_type')
        max_marks_value = request.form.get('max_marks')

        # 🔴 Validation
        if not subject_id or not exam_type or not max_marks_value:
            return "All fields are required"

        subject_id = int(subject_id)
        max_marks = float(max_marks_value)

        # 🔐 Security check
        valid = SubjectAssignment.query.filter_by(
            teacher_id=teacher.id,
            subject_id=subject_id
        ).first()

        if not valid:
            return "Unauthorized"

        student_ids = request.form.getlist('student_id')
        marks_list = request.form.getlist('marks')

        print("Student IDs:", student_ids)
        print("Marks List:", marks_list)

        try:
            saved = 0

            for student_id, mark_value in zip(student_ids, marks_list):

                # 🔥 Skip empty marks
                if mark_value.strip() == "":
                    continue

                student_id = int(student_id)
                mark = float(mark_value)

                # 🔴 Validation
                if mark < 0 or mark > max_marks:
                    return f"Invalid marks for student {student_id}"

                # 🔄 Update or Insert
                existing = Marks.query.filter_by(
                    student_id=student_id,
                    subject_id=subject_id,
                    exam_type=exam_type
                ).first()

                if existing:
                    existing.marks = mark
                    existing.max_marks = max_marks
                    existing.teacher_id = teacher.id
                else:
                    new_mark = Marks(
                        student_id=student_id,
                        subject_id=subject_id,
                        teacher_id=teacher.id,
                        marks=mark,
                        max_marks=max_marks,
                        exam_type=exam_type
                    )
                    db.session.add(new_mark)

                saved += 1

            db.session.commit()

            print("Saved rows:", saved)

            if saved == 0:
                return "No marks entered"

        except Exception as e:
            db.session.rollback()
            print("ERROR:", e)
            return "Error saving data"

        # 🔁 Reload same page with students
        return redirect(f"/add_marks?subject_id={subject_id}")
#----Post Notices---------#
@app.route('/post_notices',methods=['GET','POST'])
@login_required
def notices():


    notices = Notice.query.order_by(Notice.created_at.desc()).all()

    data = []
    for n in notices:
        user = User.query.get(n.created_by)

        data.append({
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "author": user.username if user else "Unknown",
            "date": n.created_at.strftime("%d-%m-%Y %H:%M")
        })

    return render_template("notice.html", notices=data)

@app.route('/admin_dashboard/add_notices', methods=['GET', 'POST'])
@login_required
def add_notices():

    if request.method == "POST":

        title = request.form.get("title")
        message = request.form.get("message")

        if title and message:

            new_notice = Notice(
                title=title,
                message=message,
                created_by=current_user.id
            )

            db.session.add(new_notice)
            db.session.commit()

        return redirect("/post_notices")

    return render_template("add_notices.html")

#----------------------------------------------------------------Admin Dashboard-----------------------------------------------#

#--------Add subject-------#
@app.route('/add_subjects', methods=['GET', 'POST'])
@login_required
def add_subjects():

    subjects = Subject.query.all()
    teachers = Teacher.query.all()

    return render_template(
        'add_subject.html',
        subjects=subjects,
        teachers=teachers
    )
@app.route('/add_subject1', methods=['GET', 'POST'])
@login_required
def add_subject1():

    if request.method == 'POST':
        name = request.form.get('name')
        department = request.form.get('department')
        teacher_id = request.form.get('teacher_id')

        if not name or not teacher_id:
            return "Subject name and Teacher ID required"

        # optional: check if teacher exists
        teacher = Teacher.query.get(teacher_id)
        if not teacher:
            return "Invalid Teacher ID"

        new_subject = Subject(
            name=name,
            department=department,
            teacher_id=teacher_id
        )

        db.session.add(new_subject)
        db.session.commit()

        return redirect(url_for('add_subjects'))

    subjects = Subject.query.all()
    teachers = Teacher.query.all()

    return render_template(
        'add_subject1.html',
        subjects=subjects,
        teachers=teachers
    )
#---------Add Teacher---------#
@app.route('/add_teacher',methods=['Get','POST'])
@login_required
def add_teacher():
    teachers=Teacher.query.all()
    return render_template('add_teacher.html',teachers=teachers)

@app.route('/add_teacher/add_teacher1', methods=['GET', 'POST'])
@login_required
def add_teacher1():

    if request.method == 'GET':
        return render_template('add_teacher1.html')

    # FORM DATA
    username = request.form.get("username")
    email = request.form.get("email")
    password = request.form.get("password")

    department = request.form.get("department")
    phone = request.form.get("phone")

    # VALIDATION
    if not username or not email or not password:
        return render_template("add_teacher.html", msg="Fill required fields")

    # DUPLICATE CHECK
    existing_user = User.query.filter(
        (User.username == username) | (User.email == email)
    ).first()

    if existing_user:
        return render_template("add_teacher.html", msg="User already exists")

    try:
        # CREATE USER
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),
            role="teacher"
        )

        db.session.add(user)
        db.session.flush()

        # CREATE TEACHER
        teacher = Teacher(
            user_id=user.id,
            department=department,
            phone=phone
        )

        db.session.add(teacher)
        db.session.commit()

        return redirect("/admin_dashboard")

    except Exception as e:
        db.session.rollback()
        print("ERROR:", e)
        return render_template("add_teacher.html", msg="Error occurred")


# ---------------- Add Student ---------------- #
@app.route('/add_student', methods=['GET', 'POST'])
@login_required
def add_student():
    students = Student.query.all()
    return render_template('add_student.html',students=students)
        

#---------------Add student1---- inside the add student page--------
@app.route('/add_student/add_student1', methods=['GET', 'POST'])
@login_required
def add_student1():

    if request.method == 'GET':
        return render_template('add_student1.html')

    # ✅ FORM DATA (NO JSON)
    username = request.form.get("username")
    email = request.form.get("email")
    password = request.form.get("password")

    roll = request.form.get("roll")
    department = request.form.get("department")
    year = request.form.get("year")
    phone = request.form.get("phone")

    # validation
    if not username or not email or not password or not roll:
        return render_template("add_student.html", msg="Fill required fields")

    try:
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),
            role="student"
        )

        db.session.add(user)
        db.session.flush()

        student = Student(
            user_id=user.id,
            roll_number=roll,
            department=department,
            year=year,
            phone=phone
        )

        db.session.add(student)
        db.session.commit()

        return redirect("/admin_dashboard")

    except Exception as e:
        db.session.rollback()
        return render_template("add_student.html", msg="Error occurred")
    
#------------Assign subject--------#
@app.route('/admin_dashboard/assign_subject')
@login_required
def assign_subject():

    assignments = SubjectAssignment.query.all()

    data = []
    for a in assignments:
        subject = Subject.query.get(a.subject_id)
        teacher = Teacher.query.get(a.teacher_id)
        user = User.query.get(teacher.user_id)

        data.append({
            "subject": subject.name,
            "teacher": user.username,
            "department": a.department,
            "year": a.year
        })

    return render_template("assign_subject.html", assignments=data)

#-------Assign subject1 -----------#
@app.route('/admin_dashboard/assign_subject1', methods=['GET', 'POST'])
@login_required
def assign_subject1():

    # =========================
    # 🔹 HANDLE POST
    # =========================
    if request.method == "POST":
        subject_id = request.form.get("subject_id")
        teacher_id = request.form.get("teacher_id")
        department = request.form.get("department")
        year = request.form.get("year")

        if subject_id and teacher_id and department and year:

            # Check existing assignment
            existing = SubjectAssignment.query.filter_by(
                subject_id=subject_id,
                teacher_id=teacher_id,
                department=department,
                year=year
            ).first()

            if not existing:
                new_assign = SubjectAssignment(
                    subject_id=subject_id,
                    teacher_id=teacher_id,
                    department=department,
                    year=year
                )
                db.session.add(new_assign)

                # 🔥 AUTO ASSIGN STUDENTS
                students = Student.query.filter_by(
                    department=department,
                    year=year
                ).all()

                for student in students:
                    already = StudentSubject.query.filter_by(
                        student_id=student.id,
                        subject_id=subject_id
                    ).first()

                    if not already:
                        db.session.add(StudentSubject(
                            student_id=student.id,
                            subject_id=subject_id
                        ))

                db.session.commit()

        return redirect("/admin_dashboard/assign_subject")

    # =========================
    # 🔹 HANDLE GET
    # =========================

    teachers = Teacher.query.all()
    subjects = Subject.query.all()

    # Prepare teacher data with names
    teachers_data = []
    for t in teachers:
        user = User.query.get(t.user_id)
        teachers_data.append({
            "id": t.id,
            "name": user.username if user else "No Name",
            "department": t.department
        })

    # Get departments & years
    departments = db.session.query(Student.department).distinct().all()
    years = db.session.query(Student.year).distinct().all()

    return render_template(
        "assign_subject1.html",
        teachers=teachers_data,
        subjects=subjects,
        departments=[d[0] for d in departments if d[0]],
        years=[y[0] for y in years if y[0]]
    )
    
#----------------------------------------------------------------Student Dahsboard-----------------------------------#
#-----------View attendence------------------#
@app.route('/student_dashboard/view_attendance')
@login_required
def view_attendance():

    # Get student from logged-in user
    student = Student.query.filter_by(user_id=current_user.id).first()

    attendance_data = []

    # Get all subjects of this student
    subjects = StudentSubject.query.filter_by(student_id=student.id).all()

    for sub in subjects:
        subject = Subject.query.get(sub.subject_id)

        # Total classes
        total = Attendance.query.filter_by(
            student_id=student.id,
            subject_id=subject.id
        ).count()

        # Present classes
        present = Attendance.query.filter_by(
            student_id=student.id,
            subject_id=subject.id,
            status="Present"
        ).count()

        percentage = (present / total * 100) if total > 0 else 0

        attendance_data.append({
            "subject": subject.name,
            "total": total,
            "present": present,
            "percentage": round(percentage, 2)
        })

    return render_template(
        'view_attendence.html',
        attendance=attendance_data
    )

#-------------------View marks---------------#
@app.route('/student_dashboard/view_marks')
@login_required
def view_marks():

    # Get logged-in student
    student = Student.query.filter_by(user_id=current_user.id).first()

    if not student:
        return "Student not found"

    # Get filter (Internal / Mid / Final)
    exam_filter = request.args.get('exam_type')

    # Base query (only this student)
    query = Marks.query.filter_by(student_id=student.id)

    # Apply filter if selected
    if exam_filter and exam_filter != "All":
        query = query.filter_by(exam_type=exam_filter)

    marks_records = query.all()

    marks_data = []

    for m in marks_records:
        subject = Subject.query.get(m.subject_id)

        # Calculate percentage safely
        percentage = (m.marks / m.max_marks * 100) if m.max_marks > 0 else 0

        marks_data.append({
            "subject": subject.name,
            "marks": m.marks,
            "max_marks": m.max_marks,
            "exam_type": m.exam_type,
            "percentage": round(percentage, 2)
        })

    return render_template(
        'view_marks.html',
        marks=marks_data,
        selected_filter=exam_filter if exam_filter else "All"
    )
#---------------View Fees---------------------#
@app.route('/student_dashboard/view_fees',methods=['GET','POST'])
@login_required
def view_fees():
    return render_template('view_fees.html')

@app.route('/teacher_dashboard')
@login_required
def teacher_dashboard():
    return render_template("teacher_dashboard.html")


from flask import render_template
from flask_login import login_required, current_user

@app.route('/student_dashboard')
@login_required
def student_dashboard():

    # Get student
    student = Student.query.filter_by(user_id=current_user.id).first()

    if not student:
        return "Student not found"

    # -------- SUBJECT COUNT -------- #
    total_subjects = StudentSubject.query.filter_by(student_id=student.id).count()

    # -------- ATTENDANCE -------- #
    attendance_records = Attendance.query.filter_by(student_id=student.id).all()

    total_classes = len(attendance_records)
    present_classes = len([a for a in attendance_records if a.status == "Present"])

    avg_attendance = (present_classes / total_classes * 100) if total_classes > 0 else 0

    attendance_dict = {}

    for a in attendance_records:
        subject = Subject.query.get(a.subject_id).name

        if subject not in attendance_dict:
            attendance_dict[subject] = {"total": 0, "present": 0}

        attendance_dict[subject]["total"] += 1
        if a.status == "Present":
            attendance_dict[subject]["present"] += 1

    attendance_labels = []
    attendance_data = []

    for sub, val in attendance_dict.items():
        percent = (val["present"] / val["total"] * 100) if val["total"] > 0 else 0
        attendance_labels.append(sub)
        attendance_data.append(round(percent, 2))

    # -------- MARKS -------- #
    marks_records = Marks.query.filter_by(student_id=student.id).all()

    total_percentage = 0
    marks_labels = []
    marks_data = []

    for m in marks_records:
        subject = Subject.query.get(m.subject_id).name
        percent = (m.marks / m.max_marks * 100) if m.max_marks > 0 else 0

        total_percentage += percent
        marks_labels.append(subject)
        marks_data.append(round(percent, 2))

    avg_marks = (total_percentage / len(marks_records)) if marks_records else 0

    # -------- FEES -------- #
    fees_records = Fees.query.filter_by(student_id=student.id).all()

    total_fees = sum(f.amount for f in fees_records)
    paid_fees = sum(f.amount for f in fees_records if f.status == "Paid")
    pending_fees = total_fees - paid_fees

    # -------- NOTICES -------- #
    notices = Notice.query.order_by(Notice.created_at.desc()).limit(3).all()

    # -------- ALERTS -------- #
    alerts = []

    if avg_attendance < 75:
        alerts.append("⚠️ Your attendance is below 75%")

    if pending_fees > 0:
        alerts.append("⚠️ You have pending fees")

    return render_template(
        'student_dashboard.html',
        student=student,
        avg_attendance=round(avg_attendance, 2),
        avg_marks=round(avg_marks, 2),
        pending_fees=pending_fees,
        total_subjects=total_subjects,
        notices=notices,
        alerts=alerts,
        attendance_labels=attendance_labels,
        attendance_data=attendance_data,
        marks_labels=marks_labels,
        marks_data=marks_data
    )

#----------------Route to show register page---------#
@app.route("/register", methods=["GET"])
def register_page():
    return render_template("register.html")


#----------Route for registration-----------#
@app.route("/register", methods=["POST"])
def register():

    data = request.get_json()

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    role=data.get("role")

    if not username or not email or not password:
        return jsonify({
            "status":"error",
            "message":"All fields are required"
        }),400

    # Check existing username
    if User.query.filter_by(username=username).first():
        return jsonify({
            "status":"error",
            "message":"Username already exists"
        }),400

    # Check existing email
    if User.query.filter_by(email=email).first():
        return jsonify({
            "status":"error",
            "message":"Email already exists"
        }),400

    hashed_password = generate_password_hash(password)

    new_user = User(
        username=username,
        email=email,
        password=hashed_password,
        role=role
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "status":"success",
        "message":"User registered successfully",
        "redirect": url_for('login_page')
    }),201

#--------student Chatbot--------------#
@app.route('/student_chatbot', methods=['POST'])
@login_required
def student_chatbot():

    message = request.json.get(
        "message",""
    ).lower().strip()

    student = Student.query.filter_by(
        user_id=current_user.id
    ).first()

    if not student:
        return jsonify({
            "reply":"Student not found."
        })


    # =========================
    # ATTENDANCE
    # =========================

    if "attendance" in message:

        total = Attendance.query.filter_by(
            student_id=student.id
        ).count()

        present = Attendance.query.filter_by(
            student_id=student.id,
            status="Present"
        ).count()

        percent = (
            present / total * 100
        ) if total > 0 else 0

        return jsonify({
            "reply":
            f"Your attendance is {round(percent,2)}%"
        })


    # =========================
    # MARKS
    # =========================

    elif "marks" in message:

        marks = Marks.query.filter_by(
            student_id=student.id
        ).all()

        if not marks:
            return jsonify({
             "reply":"No marks found."
            })

        reply = "Your Marks:\n\n"

        for m in marks:

            subject = Subject.query.get(
                m.subject_id
            )

            reply += (
                f"{subject.name}: "
                f"{m.marks}/{m.max_marks}\n"
            )

        return jsonify({
            "reply": reply
        })


    # =========================
    # FEES
    # =========================

    elif "fees" in message or \
         "fee" in message:

        fees = Fees.query.filter_by(
            student_id=student.id
        ).all()

        if not fees:
            return jsonify({
                "reply":"No fee records found."
            })

        pending = sum(
            f.amount for f in fees
            if f.status != "Paid"
        )

        if pending > 0:

            reply = (
             f"You have ₹{pending} "
             f"pending fees."
            )

        else:

            reply = "All fees are paid."

        return jsonify({
            "reply": reply
        })


    # =========================
    # SUBJECTS
    # =========================

    elif "subject" in message or \
         "subjects" in message:

        subs = StudentSubject.query.filter_by(
            student_id=student.id
        ).all()

        if not subs:
            return jsonify({
              "reply":"No subjects found."
            })

        names=[]

        for s in subs:

            sub = Subject.query.get(
                s.subject_id
            )

            names.append(
                sub.name
            )

        return jsonify({
            "reply":
            "Your subjects are: " +
            ", ".join(names)
        })


    # =========================
    # NOTICES
    # =========================

    elif "notice" in message or \
         "notices" in message or \
         "announcement" in message:

        notices = Notice.query.order_by(
            Notice.created_at.desc()
        ).limit(5).all()

        if not notices:

            return jsonify({
                "reply":
                "No notices available."
            })

        reply = "Latest Notices:\n\n"

        for n in notices:

            reply += (
                f"{n.title}\n"
                f"{n.message}\n\n"
            )

        return jsonify({
            "reply": reply
        })


    # =========================
    # DEFAULT
    # =========================

    else:

        return jsonify({
            "reply":
            "Ask me about attendance, "
            "marks, fees, subjects "
            "or notices."
        })
#---------logout---------#
@app.route('/logout')
@login_required
def logout():

    logout_user()

    return redirect('/login')


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)