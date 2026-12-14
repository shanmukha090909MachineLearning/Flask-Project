
from app import app
from database import db
from models import User, Department, Course, Student, Staff

from werkzeug.security import generate_password_hash
from datetime import date


with app.app_context():

    # --------------------------------
    # 1. INSERT DEPARTMENTS
    # --------------------------------

    departments_data = [
        {
            "name": "Computer Science",
            "code": "CSE",
            "description": "Computer Science Department"
        },
        {
            "name": "Electronics and Communication",
            "code": "ECE",
            "description": "Electronics Department"
        },
        {
            "name": "Mechanical Engineering",
            "code": "ME",
            "description": "Mechanical Department"
        }
    ]

    for item in departments_data:

        department = Department.query.filter_by(
            code=item["code"]
        ).first()

        if not department:
            department = Department(**item)
            db.session.add(department)

    db.session.flush()

    print("Departments inserted successfully!")


    # --------------------------------
    # 2. INSERT COURSES
    # --------------------------------

    cse = Department.query.filter_by(code="CSE").first()
    ece = Department.query.filter_by(code="ECE").first()
    me = Department.query.filter_by(code="ME").first()

    courses_data = [
        ("B.Tech Computer Science", "BTECH-CSE", 4, cse),
        ("B.Tech Artificial Intelligence", "BTECH-AI", 4, cse),
        ("B.Tech Data Science", "BTECH-DS", 4, cse),
        ("B.Tech Electronics", "BTECH-ECE", 4, ece),
        ("B.Tech Mechanical", "BTECH-ME", 4, me)
    ]

    for name, code, duration, department in courses_data:

        course = Course.query.filter_by(code=code).first()

        if not course:
            course = Course(
                name=name,
                code=code,
                duration_years=duration,
                department_id=department.id
            )

            db.session.add(course)

    db.session.flush()

    print("Courses inserted successfully!")


    # --------------------------------
    # 3. INSERT STUDENTS
    # --------------------------------

    cse_course = Course.query.filter_by(code="BTECH-CSE").first()
    ai_course = Course.query.filter_by(code="BTECH-AI").first()
    ds_course = Course.query.filter_by(code="BTECH-DS").first()
    ece_course = Course.query.filter_by(code="BTECH-ECE").first()
    me_course = Course.query.filter_by(code="BTECH-ME").first()

    students_data = [
        ("STU1001", "Rahul", "Kumar", "rahul@example.com", "9876500001", "Male", date(2003, 5, 12), 2022, "Hyderabad", cse_course),
        ("STU1002", "Priya", "Sharma", "priya@example.com", "9876500002", "Female", date(2004, 2, 15), 2022, "Bangalore", ai_course),
        ("STU1003", "Kiran", "Reddy", "kiran@example.com", "9876500003", "Male", date(2003, 8, 20), 2022, "Vijayawada", ds_course),
        ("STU1004", "Ananya", "Rao", "ananya@example.com", "9876500004", "Female", date(2004, 1, 10), 2023, "Hyderabad", cse_course),
        ("STU1005", "Arjun", "Patel", "arjun@example.com", "9876500005", "Male", date(2003, 11, 5), 2022, "Mumbai", ece_course),
        ("STU1006", "Sneha", "Nair", "sneha@example.com", "9876500006", "Female", date(2004, 6, 18), 2023, "Kochi", ece_course),
        ("STU1007", "Vikram", "Singh", "vikram@example.com", "9876500007", "Male", date(2003, 3, 22), 2022, "Delhi", me_course),
        ("STU1008", "Divya", "Krishna", "divya@example.com", "9876500008", "Female", date(2004, 9, 14), 2023, "Chennai", ds_course),
        ("STU1009", "Manoj", "Kumar", "manoj@example.com", "9876500009", "Male", date(2003, 12, 2), 2022, "Guntur", cse_course),
        ("STU1010", "Pooja", "Verma", "pooja@example.com", "9876500010", "Female", date(2004, 4, 25), 2023, "Pune", ai_course)
    ]

    for item in students_data:

        student = Student.query.filter_by(
            admission_number=item[0]
        ).first()

        if not student:

            student = Student(
                admission_number=item[0],
                first_name=item[1],
                last_name=item[2],
                email=item[3],
                phone=item[4],
                gender=item[5],
                date_of_birth=item[6],
                admission_year=item[7],
                address=item[8],
                course_id=item[9].id
            )

            db.session.add(student)

    db.session.flush()

    print("Students inserted successfully!")


    # --------------------------------
    # 4. INSERT STAFF
    # --------------------------------

    staff_data = [
        ("EMP1001", "Ramesh", "Kumar", "ramesh@example.com", "9886500001", "HOD", cse),
        ("EMP1002", "Suresh", "Rao", "suresh@example.com", "9886500002", "Professor", cse),
        ("EMP1003", "Meena", "Sharma", "meena@example.com", "9886500003", "Assistant Professor", ece),
        ("EMP1004", "Arvind", "Patel", "arvind@example.com", "9886500004", "Professor", me),
        ("EMP1005", "Lakshmi", "Devi", "lakshmi@example.com", "9886500005", "Lecturer", ece)
    ]

    for item in staff_data:

        staff = Staff.query.filter_by(
            employee_number=item[0]
        ).first()

        if not staff:

            staff = Staff(
                employee_number=item[0],
                first_name=item[1],
                last_name=item[2],
                email=item[3],
                phone=item[4],
                designation=item[5],
                department_id=item[6].id
            )

            db.session.add(staff)

    db.session.flush()

    print("Staff records inserted successfully!")


    # --------------------------------
    # 5. INSERT ADMIN USER
    # --------------------------------

    admin = User.query.filter_by(
        username="admin"
    ).first()

    if not admin:

        admin = User(
            username="admin",
            email="admin@flaskproject.com",
            password_hash=generate_password_hash("Admin@123"),
            role="admin",
            is_active=True
        )

        db.session.add(admin)

    # Save everything
    db.session.commit()

    print("--------------------------------")
    print("ALL SAMPLE DATA INSERTED!")
    print("--------------------------------")
    print("\nDATABASE RECORD COUNTS")

    print("Departments:", Department.query.count())
    print("Courses:", Course.query.count())
    print("Students:", Student.query.count())
    print("Staff:", Staff.query.count())
    print("Users:", User.query.count())