
from database import db


# 1. USER TABLE
class User(db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, default=True)


# 2. DEPARTMENT TABLE
class Department(db.Model):

    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text)

    courses = db.relationship("Course", back_populates="department")
    staff_members = db.relationship("Staff", back_populates="department")


# 3. COURSE TABLE
class Course(db.Model):

    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    duration_years = db.Column(db.Integer, nullable=False)

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id"),
        nullable=False
    )

    department = db.relationship(
        "Department",
        back_populates="courses"
    )

    students = db.relationship("Student", back_populates="course")


# 4. STUDENT TABLE
class Student(db.Model):

    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)

    admission_number = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(15))

    gender = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)

    admission_year = db.Column(db.Integer)
    address = db.Column(db.Text)

    status = db.Column(db.String(20), default="Active")

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    course = db.relationship(
        "Course",
        back_populates="students"
    )


# 5. STAFF TABLE
class Staff(db.Model):

    __tablename__ = "staff"

    id = db.Column(db.Integer, primary_key=True)

    employee_number = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(15))

    designation = db.Column(db.String(100))

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id"),
        nullable=False
    )

    department = db.relationship(
        "Department",
        back_populates="staff_members"
    )
