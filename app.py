from flask import *
from datetime import date
# from werkzeug.security import check_password_hash
from functools import wraps
import requests
from flask_session import Session
import os
import secrets
import hmac


def role_required(required_role):
    def decorator(view_function):
        @wraps(view_function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for(f"{required_role}_login"))

            if session.get("role") != required_role:
                return "Access Denied: Unauthorized role", 403

            return view_function(*args, **kwargs)

        return wrapper
    return decorator


# Create Flask application
# Create Flask application
app = Flask(__name__)

API_BASE_URL = "http://127.0.0.1:8000"

# Secret key from environment variable
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is missing")

# Server-side session configuration
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_USE_SIGNER"] = True
app.config["SESSION_FILE_DIR"] = os.path.join(
    app.instance_path, "flask_session"
)

os.makedirs(app.config["SESSION_FILE_DIR"], exist_ok=True)

# Initialize Flask-Session
Session(app)

# Admin Authentication Decorator
def admin_required(view_function):

    @wraps(view_function)
    def decorated_function(*args, **kwargs):

        print("\n========== ADMIN CHECK ==========")
        print("REQUEST PATH:", request.path)
        print("REQUEST METHOD:", request.method)
        print("USER ID:", session.get("user_id"))
        print("ROLE:", session.get("role"))

        if "user_id" not in session or session.get("role") != "admin":

            print("RESULT: ACCESS DENIED")

            flash("Please login as Admin to access this page.", "error")

            return redirect(url_for("admin_login"))

        print("RESULT: ACCESS GRANTED")
        print("================================\n")

        return view_function(*args, **kwargs)

    return decorated_function



@app.context_processor
def inject_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    return {
        "csrf_token": session["csrf_token"]
    }










# Home Page
@app.route("/")
def home():
    return render_template("home.html")



# Admin Login
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    login_error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        try:
            response = requests.post(
                f"{API_BASE_URL}/auth/login",
                json={
                    "username": username,
                    "password": password
                },
                timeout=10
            )

            if response.status_code == 200:
                admin = response.json()

                if admin["role"] != "admin":
                    login_error = "Access denied. Admin account required."
                else:
                    session["user_id"] = admin["user_id"]
                    session["username"] = admin["username"]
                    session["role"] = admin["role"]
                    session["access_token"] = admin["access_token"] 

                    return redirect(url_for("admin_dashboard"))

            else:
                login_error = "Invalid username or password."

        except requests.RequestException:
            login_error = "Unable to connect to the login server."

    return render_template(
        "login.html",
        role="Admin",
        login_error=login_error
    )


# ADMIN DASHBOARD — ADD HERE

@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():

    print("ADMIN DASHBOARD FUNCTION CALLED")

    try:
        # Get Admin JWT token from Flask session
        token = session.get("access_token")
        print("ADMIN TOKEN PRESENT:",bool(token))

        # Prepare Authorization header
        headers = {
            "Authorization": f"Bearer {token}"
        }

        # Fetch counts from FastAPI
        students_response = requests.get(
            f"{API_BASE_URL}/students/",
            headers=headers,
            timeout=10
        )
        students_response.raise_for_status()

        staff_response = requests.get(
            f"{API_BASE_URL}/staff/",
            headers=headers,
            timeout=10
        )
        staff_response.raise_for_status()

        courses_response = requests.get(
            f"{API_BASE_URL}/courses/",
            headers=headers,
            timeout=10
        )
        courses_response.raise_for_status()

        departments_response = requests.get(
            f"{API_BASE_URL}/departments/",
            headers=headers,
            timeout=10
        )
        departments_response.raise_for_status()

        # Calculate counts
        student_count = len(students_response.json())
        staff_count = len(staff_response.json())
        course_count = len(courses_response.json())
        department_count = len(departments_response.json())

        print("STUDENT COUNT:", student_count)
        print("STAFF COUNT:", staff_count)
        print("COURSE COUNT:", course_count)
        print("DEPARTMENT COUNT:", department_count)

    except requests.RequestException as e:
        print("ADMIN DASHBOARD ERROR:", repr(e))

        if e.response is not None:
            print("STATUS CODE:", e.response.status_code)
            print("ERROR RESPONSE:", e.response.text)

        flash("Unable to fetch dashboard data from the server.", "error")

        student_count = 0
        staff_count = 0
        course_count = 0
        department_count = 0

    return render_template(
        "admin_dashboard.html",
        student_count=student_count,
        staff_count=staff_count,
        course_count=course_count,
        department_count=department_count
    )


#staff_dashboard

@app.route("/staff/dashboard")

@app.route("/staff/dashboard")
@role_required("staff")
def staff_dashboard():

    token = session.get("access_token")

    response = requests.get(
        f"{API_BASE_URL}/staff/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=10
    )

    if response.status_code != 200:
        return f"Unable to retrieve staff profile: {response.text}", response.status_code

    staff = response.json()

    return render_template(
        "staff_dashboard.html",
        staff=staff
    )




# student_dashboard
@app.route("/student/dashboard")
@role_required("student")
def student_dashboard():

    token = session.get("access_token")

    response = requests.get(
        "http://127.0.0.1:8000/students/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    if response.status_code != 200:
        return f"Unable to retrieve student profile: {response.text}", response.status_code

    student = response.json()

    return render_template(
        "student_dashboard.html",
        student=student
    )



# ADMIN LOGOUT — ADD BELOW DASHBOARD
@app.route("/admin/logout")
def admin_logout():

    session.clear()

    return redirect(url_for("admin_login"))


# =====================================
# AI AGENT - CHAT ROUTE
# =====================================

@app.route("/ai/chat", methods=["POST"])
def ai_chat():

    # 1. Verify Flask session
    if "user_id" not in session:
        return jsonify({
            "error": "Please login first."
        }), 401

    # 2. Retrieve user's JWT access token
    token = session.get("access_token")

    if not token:
        return jsonify({
            "error": "Access token not found. Please login again."
        }), 401

    # 3. Receive message from browser
    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({
            "error": "Message cannot be empty."
        }), 400

    if len(user_message) > 2000:
        return jsonify({
            "error": "Message is too long."
        }), 400

    # 4. Prepare JWT Authorization header
    headers = {
        "Authorization": f"Bearer {token}"
    }

    # 5. Send message to FastAPI AI Agent
    try:
        response = requests.post(
            f"{API_BASE_URL}/ai/chat",
            json={
                "message": user_message
            },
            headers=headers,
            timeout=60
        )

        # 6. Forward FastAPI response
        try:
            api_response = response.json()
        except ValueError:
            api_response = {
                "error": "Invalid response from AI server."
            }

        return jsonify(api_response), response.status_code

    except requests.Timeout:
        return jsonify({
            "error": "AI server took too long to respond."
        }), 504

    except requests.RequestException:
        return jsonify({
            "error": "Unable to connect to AI server."
        }), 502




















# Staff Login

# Staff Login

@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    login_error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        try:
            response = requests.post(
                f"{API_BASE_URL}/auth/login",
                json={
                    "username": username,
                    "password": password
                },
                timeout=10
            )

            if response.status_code == 200:
                staff = response.json()

                if staff["role"] != "staff":
                    login_error = "Access denied. Staff account required."

                else:
                    session["user_id"] = staff["user_id"]
                    session["username"] = staff["username"]
                    session["role"] = staff["role"]
                    session["access_token"] = staff["access_token"]

                    return redirect(url_for("staff_dashboard"))

            else:
                login_error = "Invalid username or password."

        except requests.RequestException:
            login_error = "Unable to connect to the login server."

    return render_template(
        "login.html",
        role="Staff",
        login_error=login_error
    )







# Student Login


@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    login_error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        try:
            response = requests.post(
                f"{API_BASE_URL}/auth/login",
                json={
                    "username": username,
                    "password": password
                },
                timeout=10
            )

            if response.status_code == 200:
                student = response.json()

                if student["role"] != "student":
                    login_error = "Access denied. Student account required."

                else:
                    session["user_id"] = student["user_id"]
                    session["username"] = student["username"]
                    session["role"] = student["role"]
                    session["access_token"] = student["access_token"]

                    return redirect(url_for("student_dashboard"))

            else:
                login_error = "Invalid username or password."

        except requests.RequestException:
            login_error = "Unable to connect to the login server."

    return render_template(
        "login.html",
        role="Student",
        login_error=login_error
    )




# Student : View students  Page

@app.route("/students")
@admin_required
def student_list():

    try:
        response = requests.get(
            f"{API_BASE_URL}/students/",
            timeout=10
        )
        response.raise_for_status()
        students = response.json()

        # Fetch courses to display course names
        response = requests.get(
            f"{API_BASE_URL}/courses/",
            timeout=10
        )
        response.raise_for_status()
        courses = response.json()

        # Attach course details to each student
        for student in students:
            student["course"] = next(
                (
                    course for course in courses
                    if course["id"] == student["course_id"]
                ),
                None
            )

    except requests.RequestException:
        students = []
        flash("Unable to fetch students from the server.", "error")

    return render_template(
        "students.html",
        students=students
    )



# =====================================
# STAFF MANAGEMENT - VIEW STAFF
# =====================================

@app.route("/staff")
@admin_required
def staff_list():

    try:
        # Fetch staff members
        response = requests.get(
            f"{API_BASE_URL}/staff/",
            timeout=10
        )
        response.raise_for_status()
        staff_members = response.json()

        # Fetch departments
        dept_response = requests.get(
            f"{API_BASE_URL}/departments/",
            timeout=10
        )
        dept_response.raise_for_status()
        departments = dept_response.json()

        # Attach department details to each staff member
        for staff in staff_members:
            staff["department"] = next(
                (
                    dept for dept in departments
                    if dept["id"] == staff["department_id"]
                ),
                None
            )

    except requests.RequestException:
        staff_members = []
        flash("Unable to fetch staff members from the server.", "error")

    return render_template(
        "staff.html",
        staff_members=staff_members
    )


# =====================================
# STAFF MANAGEMENT - ADD STAFF
# =====================================

@app.route("/staff/add", methods=["GET", "POST"])
@admin_required
def add_staff():

    try:
        response = requests.get(
            f"{API_BASE_URL}/departments/",
            timeout=10
        )
        response.raise_for_status()
        departments = response.json()

    except requests.RequestException:
        departments = []
        flash("Unable to fetch departments from the server.", "error")

    if request.method == "POST":

        employee_number = request.form.get("employee_number", "").strip()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        designation = request.form.get("designation", "").strip()
        department_id_value = request.form.get("department_id", "").strip()

        if not all([
            employee_number,
            first_name,
            last_name,
            email,
            department_id_value
        ]):
            return render_template(
                "add_staff.html",
                departments=departments,
                error="Please fill in all required fields."
            )

        try:
            department_id = int(department_id_value)

            selected_department = next(
                (d for d in departments if d["id"] == department_id),
                None
            )

            if not selected_department:
                raise ValueError("Please select a valid department.")

            # Fetch existing staff to check duplicates
            response = requests.get(
                f"{API_BASE_URL}/staff/",
                timeout=10
            )
            response.raise_for_status()
            existing_staff = response.json()

            for staff in existing_staff:
                if staff["employee_number"] == employee_number:
                    raise ValueError("Employee number already exists.")

                if staff["email"].lower() == email:
                    raise ValueError("Email address already exists.")

            staff_data = {
                "employee_number": employee_number,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone or None,
                "designation": designation or None,
                "department_id": department_id
            }

            response = requests.post(
                f"{API_BASE_URL}/staff/",
                json=staff_data,
                timeout=10
            )

            response.raise_for_status()

            flash("Staff member registered successfully.", "success")

            return redirect(url_for("staff_list"))

        except (ValueError, TypeError) as error:
            return render_template(
                "add_staff.html",
                departments=departments,
                error=str(error)
            )

        except requests.RequestException:
            return render_template(
                "add_staff.html",
                departments=departments,
                error="Unable to register staff. Please try again."
            )

    return render_template(
        "add_staff.html",
        departments=departments
    )


# =====================================
# STAFF MANAGEMENT - EDIT STAFF
# =====================================

@app.route("/staff/edit/<int:staff_id>", methods=["GET", "POST"])
@admin_required
def edit_staff(staff_id):

    try:
        # Fetch staff member from FastAPI
        response = requests.get(
            f"{API_BASE_URL}/staff/{staff_id}",
            timeout=10
        )

        if response.status_code == 404:
            return "Staff member not found", 404

        response.raise_for_status()
        staff = response.json()

        # Fetch departments from FastAPI
        dept_response = requests.get(
            f"{API_BASE_URL}/departments/",
            timeout=10
        )
        dept_response.raise_for_status()
        departments = dept_response.json()

        # Attach department details for the template
        staff["department"] = next(
            (
                dept for dept in departments
                if dept["id"] == staff["department_id"]
            ),
            None
        )

    except requests.RequestException:
        return "Unable to fetch staff details from the server.", 500

    if request.method == "POST":

        try:
            employee_number = request.form.get(
                "employee_number", ""
            ).strip()

            first_name = request.form.get(
                "first_name", ""
            ).strip()

            last_name = request.form.get(
                "last_name", ""
            ).strip()

            email = request.form.get(
                "email", ""
            ).strip().lower()

            if not all([
                employee_number,
                first_name,
                last_name,
                email
            ]):
                raise ValueError("Please fill in all required fields.")

            # Check department selection
            department_id = int(
                request.form.get("department_id", "")
            )

            selected_department = next(
                (
                    dept for dept in departments
                    if dept["id"] == department_id
                ),
                None
            )

            if not selected_department:
                raise ValueError("Please select a valid department.")

            # Check duplicate employee number and email
            response = requests.get(
                f"{API_BASE_URL}/staff/",
                timeout=10
            )
            response.raise_for_status()
            existing_staff = response.json()

            for item in existing_staff:
                if item["id"] != staff_id:
                    if item["employee_number"] == employee_number:
                        raise ValueError("Employee number already exists.")

                    if item["email"].lower() == email:
                        raise ValueError("Email already exists.")

            # Prepare updated staff data
            staff_data = {
                "employee_number": employee_number,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": request.form.get(
                    "phone", ""
                ).strip() or None,
                "designation": request.form.get(
                    "designation", ""
                ).strip() or None,
                "department_id": department_id
            }

            # Update through FastAPI
            update_response = requests.put(
                f"{API_BASE_URL}/staff/{staff_id}",
                json=staff_data,
                timeout=10
            )
            update_response.raise_for_status()

            flash("Staff details updated successfully.", "success")

            return redirect(url_for("staff_list"))

        except (ValueError, TypeError) as error:
            return render_template(
                "edit_staff.html",
                staff=staff,
                departments=departments,
                error=str(error)
            )

        except requests.RequestException:
            return render_template(
                "edit_staff.html",
                staff=staff,
                departments=departments,
                error="Unable to update staff details."
            )

    return render_template(
        "edit_staff.html",
        staff=staff,
        departments=departments
    )


# =====================================
# STAFF MANAGEMENT - DELETE STAFF
# =====================================

@app.route("/staff/delete/<int:staff_id>", methods=["POST"])
@admin_required
def delete_staff(staff_id):

    try:
        # Check whether staff member exists
        response = requests.get(
            f"{API_BASE_URL}/staff/{staff_id}",
            timeout=10
        )

        if response.status_code == 404:
            return "Staff member not found", 404

        response.raise_for_status()

        # Delete staff member through FastAPI
        delete_response = requests.delete(
            f"{API_BASE_URL}/staff/{staff_id}",
            timeout=10
        )

        delete_response.raise_for_status()

        flash("Staff member deleted successfully.", "success")

    except requests.RequestException:
        flash("Unable to delete staff member.", "error")

    return redirect(url_for("staff_list"))


# =====================================
# DEPARTMENT MANAGEMENT - VIEW DEPARTMENTS
# =====================================

@app.route("/departments")
@admin_required
def department_list():

    try:
        response = requests.get(
            f"{API_BASE_URL}/departments/",
            timeout=10
        )

        response.raise_for_status()

        departments = response.json()

    except requests.RequestException:
        departments = []
        flash("Unable to fetch departments from the server.", "error")

    return render_template(
        "departments.html",
        departments=departments
    )

# =====================================
# DEPARTMENT MANAGEMENT - ADD DEPARTMENT
# =====================================

@app.route("/departments/add", methods=["GET", "POST"])
@admin_required
def add_department():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip().upper()
        description = request.form.get("description", "").strip()

        # Validate required fields
        if not name or not code:
            return render_template(
                "add_department.html",
                error="Department name and code are required."
            )

        # Send department data to FastAPI
        department_data = {
            "name": name,
            "code": code,
            "description": description or None
        }

        try:
            response = requests.post(
                f"{API_BASE_URL}/departments/",
                json=department_data,
                timeout=10
            )

            if response.status_code in (400, 409, 422):
                return render_template(
                    "add_department.html",
                    error="Department name or code may already exist. Please check."
                )

            response.raise_for_status()

            flash("Department added successfully.", "success")

            return redirect(url_for("department_list"))

        except requests.RequestException:
            return render_template(
                "add_department.html",
                error="Unable to add department. Please try again."
            )

    return render_template("add_department.html")


# =====================================
# DEPARTMENT MANAGEMENT - EDIT DEPARTMENT
# =====================================

@app.route("/departments/edit/<int:department_id>", methods=["GET", "POST"])
@admin_required
def edit_department(department_id):

    # Fetch department from FastAPI
    try:
        response = requests.get(
            f"{API_BASE_URL}/departments/{department_id}",
            timeout=10
        )

        if response.status_code == 404:
            return "Department not found", 404

        response.raise_for_status()
        department = response.json()

    except requests.RequestException:
        return "Unable to fetch department from the server.", 500

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip().upper()
        description = request.form.get("description", "").strip()

        if not name or not code:
            return render_template(
                "edit_department.html",
                department=department,
                error="Department name and code are required."
            )

        try:
            # Check duplicate names and codes using FastAPI
            response = requests.get(
                f"{API_BASE_URL}/departments/",
                timeout=10
            )
            response.raise_for_status()
            departments = response.json()

            for item in departments:
                if item["id"] != department_id:
                    if item["name"].lower() == name.lower():
                        return render_template(
                            "edit_department.html",
                            department=department,
                            error="Department name already exists."
                        )

                    if item["code"].upper() == code:
                        return render_template(
                            "edit_department.html",
                            department=department,
                            error="Department code already exists."
                        )

            # Send updated data to FastAPI
            department_data = {
                "name": name,
                "code": code,
                "description": description or None
            }

            response = requests.put(
                f"{API_BASE_URL}/departments/{department_id}",
                json=department_data,
                timeout=10
            )

            response.raise_for_status()

            flash("Department updated successfully.", "success")
            return redirect(url_for("department_list"))

        except requests.RequestException:
            return render_template(
                "edit_department.html",
                department=department,
                error="Unable to update department. Please try again."
            )

    return render_template(
        "edit_department.html",
        department=department
    )



# =====================================
# DEPARTMENT MANAGEMENT - DELETE DEPARTMENT
# =====================================

@app.route("/departments/delete/<int:department_id>", methods=["POST"])
@admin_required
def delete_department(department_id):

    try:
        # Check whether department exists
        response = requests.get(
            f"{API_BASE_URL}/departments/{department_id}",
            timeout=10
        )

        if response.status_code == 404:
            return "Department not found", 404

        response.raise_for_status()

        # Fetch courses and staff from FastAPI
        courses_response = requests.get(
            f"{API_BASE_URL}/courses/",
            timeout=10
        )
        courses_response.raise_for_status()
        courses = courses_response.json()

        staff_response = requests.get(
            f"{API_BASE_URL}/staff/",
            timeout=10
        )
        staff_response.raise_for_status()
        staff_members = staff_response.json()

        # Check whether courses or staff are assigned
        has_courses = any(
            course["department_id"] == department_id
            for course in courses
        )

        has_staff = any(
            staff["department_id"] == department_id
            for staff in staff_members
        )

        if has_courses or has_staff:
            flash(
                "Cannot delete this department. Courses or staff are assigned to it.",
                "error"
            )
            return redirect(url_for("department_list"))

        # Delete department through FastAPI
        delete_response = requests.delete(
            f"{API_BASE_URL}/departments/{department_id}",
            timeout=10
        )
        delete_response.raise_for_status()

        flash("Department deleted successfully.", "success")

    except requests.RequestException:
        flash("Unable to delete department.", "error")

    return redirect(url_for("department_list"))



# =====================================
# COURSE MANAGEMENT - VIEW COURSES
# =====================================

@app.route("/courses")
@admin_required
def course_list():

    try:
        # Fetch courses from FastAPI
        response = requests.get(
            f"{API_BASE_URL}/courses/",
            timeout=10
        )
        response.raise_for_status()
        courses = response.json()

        # Fetch departments from FastAPI
        dept_response = requests.get(
            f"{API_BASE_URL}/departments/",
            timeout=10
        )
        dept_response.raise_for_status()
        departments = dept_response.json()

        # Attach department details to each course
        for course in courses:
            course["department"] = next(
                (
                    dept for dept in departments
                    if dept["id"] == course["department_id"]
                ),
                None
            )

    except requests.RequestException:
        courses = []
        flash("Unable to fetch courses from the server.", "error")

    return render_template(
        "courses.html",
        courses=courses
    )



# =====================================
# COURSE MANAGEMENT - ADD COURSE
# =====================================

@app.route("/courses/add", methods=["GET", "POST"])
@admin_required
def add_course():

    try:
        response = requests.get(f"{API_BASE_URL}/departments/", timeout=10)
        response.raise_for_status()
        departments = response.json()
    except requests.RequestException:
        departments = []
        flash("Unable to fetch departments from the server.", "error")
        return redirect(url_for("course_list"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip().upper()
        duration = request.form.get("duration_years", "").strip()
        department_id = request.form.get("department_id", "").strip()

        if not all([name, code, duration, department_id]):
            flash("All fields are required.", "error")
            return render_template("add_course.html", departments=departments)

        try:
            duration = int(duration)
            department_id = int(department_id)

            if duration <= 0:
                raise ValueError

        except ValueError:
            flash("Enter a valid duration and department.", "error")
            return render_template("add_course.html", departments=departments)

        department_exists = any(
            dept["id"] == department_id for dept in departments
        )

        if not department_exists:
            flash("Selected department does not exist.", "error")
            return render_template("add_course.html", departments=departments)

        try:
            response = requests.get(f"{API_BASE_URL}/courses/", timeout=10)
            response.raise_for_status()
            courses = response.json()

            if any(course["code"] == code for course in courses):
                flash("Course code already exists.", "error")
                return render_template("add_course.html", departments=departments)

            response = requests.post(
                f"{API_BASE_URL}/courses/",
                json={
                    "name": name,
                    "code": code,
                    "duration_years": duration,
                    "department_id": department_id
                },
                timeout=10
            )
            response.raise_for_status()

            flash("Course added successfully.", "success")
            return redirect(url_for("course_list"))

        except requests.RequestException:
            flash("Unable to add course. Please try again.", "error")

    return render_template("add_course.html", departments=departments)



# =====================================
# COURSE MANAGEMENT - EDIT COURSE
# =====================================

@app.route("/courses/edit/<int:course_id>", methods=["GET", "POST"])
@admin_required
def edit_course(course_id):

    try:
        response = requests.get(
            f"{API_BASE_URL}/courses/{course_id}", timeout=10
        )
        response.raise_for_status()
        course = response.json()

        response = requests.get(
            f"{API_BASE_URL}/departments/", timeout=10
        )
        response.raise_for_status()
        departments = response.json()

        course["department"] = next(
            (dept for dept in departments
             if dept["id"] == course["department_id"]),
            None
        )

    except requests.RequestException:
        flash("Unable to fetch course details.", "error")
        return redirect(url_for("course_list"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip().upper()
        duration = request.form.get("duration_years", "").strip()
        department_id = request.form.get("department_id", "").strip()

        if not all([name, code, duration, department_id]):
            flash("All fields are required.", "error")
            return render_template(
                "edit_course.html",
                course=course,
                departments=departments
            )

        try:
            duration = int(duration)
            department_id = int(department_id)

            if duration <= 0:
                raise ValueError

        except ValueError:
            flash("Enter a valid duration and department.", "error")
            return render_template(
                "edit_course.html",
                course=course,
                departments=departments
            )

        if not any(dept["id"] == department_id for dept in departments):
            flash("Selected department does not exist.", "error")
            return render_template(
                "edit_course.html",
                course=course,
                departments=departments
            )

        try:
            response = requests.get(
                f"{API_BASE_URL}/courses/", timeout=10
            )
            response.raise_for_status()
            courses = response.json()

            duplicate = any(
                item["code"] == code and item["id"] != course_id
                for item in courses
            )

            if duplicate:
                flash("Course code already exists.", "error")
                return render_template(
                    "edit_course.html",
                    course=course,
                    departments=departments
                )

            response = requests.put(
                f"{API_BASE_URL}/courses/{course_id}",
                json={
                    "name": name,
                    "code": code,
                    "duration_years": duration,
                    "department_id": department_id
                },
                timeout=10
            )
            response.raise_for_status()

            flash("Course updated successfully.", "success")
            return redirect(url_for("course_list"))

        except requests.RequestException:
            flash("Unable to update course.", "error")

    return render_template(
        "edit_course.html",
        course=course,
        departments=departments
    )
# =====================================
# COURSE MANAGEMENT - DELETE COURSE
# =====================================

@app.route("/courses/delete/<int:course_id>", methods=["POST"])
@admin_required
def delete_course(course_id):

    try:
        # Check whether the course exists
        response = requests.get(
            f"{API_BASE_URL}/courses/{course_id}", timeout=10
        )
        response.raise_for_status()

        # Check whether students are assigned to this course
        response = requests.get(
            f"{API_BASE_URL}/students/", timeout=10
        )
        response.raise_for_status()
        students = response.json()

        assigned_students = [
            student for student in students
            if student["course_id"] == course_id
        ]

        if assigned_students:
            flash(
                "Cannot delete this course because students are assigned to it.",
                "error"
            )
            return redirect(url_for("course_list"))

        # Delete the course
        response = requests.delete(
            f"{API_BASE_URL}/courses/{course_id}", timeout=10
        )
        response.raise_for_status()

        flash("Course deleted successfully.", "success")

    except requests.RequestException:
        flash("Unable to delete course.", "error")

    return redirect(url_for("course_list"))




# Add New Student

@app.route("/students/add", methods=["GET", "POST"])
@admin_required
def add_student():

    # Fetch available courses from FastAPI
    try:
        response = requests.get(
            f"{API_BASE_URL}/courses/",
            timeout=10
        )
        response.raise_for_status()
        courses = response.json()

    except requests.RequestException:
        flash("Unable to fetch courses from the server.", "error")
        return redirect(url_for("student_list"))

    if request.method == "POST":

        admission_number = request.form.get("admission_number", "").strip()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        gender = request.form.get("gender", "").strip()
        dob_value = request.form.get("date_of_birth", "").strip()
        admission_year_value = request.form.get("admission_year", "").strip()
        address = request.form.get("address", "").strip()
        course_id_value = request.form.get("course_id", "").strip()

        # Validate required fields
        if not all([
            admission_number,
            first_name,
            last_name,
            email,
            admission_year_value,
            course_id_value
        ]):
            return render_template(
                "add_student.html",
                courses=courses,
                error="Please fill in all required fields."
            )

        try:
            admission_year = int(admission_year_value)
            course_id = int(course_id_value)

            dob = date.fromisoformat(dob_value) if dob_value else None

            if admission_year <= 0:
                raise ValueError("Please enter a valid admission year.")

        except ValueError as error:
            return render_template(
                "add_student.html",
                courses=courses,
                error=str(error)
            )

        # Validate selected course
        if not any(course["id"] == course_id for course in courses):
            return render_template(
                "add_student.html",
                courses=courses,
                error="Please select a valid course."
            )

        try:
            # Fetch existing students for duplicate checks
            response = requests.get(
                f"{API_BASE_URL}/students/",
                timeout=10
            )
            response.raise_for_status()
            students = response.json()

            if any(
                student["admission_number"] == admission_number
                for student in students
            ):
                return render_template(
                    "add_student.html",
                    courses=courses,
                    error="Admission number already exists."
                )

            if any(
                student["email"].lower() == email
                for student in students
            ):
                return render_template(
                    "add_student.html",
                    courses=courses,
                    error="Email address already exists."
                )

            # Send new student data to FastAPI
            response = requests.post(
                f"{API_BASE_URL}/students/",
                json={
                    "admission_number": admission_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": email,
                    "phone": phone or None,
                    "gender": gender or None,
                    "date_of_birth": dob.isoformat() if dob else None,
                    "admission_year": admission_year,
                    "address": address or None,
                    "course_id": course_id,
                    "status": "Active"
                },
                timeout=10
            )
            response.raise_for_status()

            flash("Student registered successfully.", "success")
            return redirect(url_for("student_list"))

        except requests.RequestException:
            flash("Unable to register student. Please try again.", "error")

    return render_template(
        "add_student.html",
        courses=courses
    )



# =====================================
# EDIT STUDENT
# =====================================


@app.route("/students/edit/<int:student_id>", methods=["GET", "POST"])
@admin_required
def edit_student(student_id):

    # Fetch student details from FastAPI
    try:
        response = requests.get(
            f"{API_BASE_URL}/students/{student_id}",
            timeout=10
        )

        if response.status_code == 404:
            return "Student not found", 404

        response.raise_for_status()
        student = response.json()

        # Fetch available courses
        response = requests.get(
            f"{API_BASE_URL}/courses/",
            timeout=10
        )
        response.raise_for_status()
        courses = response.json()

        # Attach course details for the HTML template
        student["course"] = next(
            (
                course for course in courses
                if course["id"] == student["course_id"]
            ),
            None
        )

    except requests.RequestException:
        return "Unable to fetch student details from the server.", 500

    if request.method == "POST":

        try:
            admission_number = request.form.get(
                "admission_number", ""
            ).strip()

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip().lower()

            if not all([
                admission_number,
                first_name,
                last_name,
                email
            ]):
                raise ValueError("Please fill all required fields.")

            # Check duplicate admission number and email
            response = requests.get(
                f"{API_BASE_URL}/students/",
                timeout=10
            )
            response.raise_for_status()
            students = response.json()

            for existing in students:
                if existing["id"] != student_id:

                    if existing["admission_number"] == admission_number:
                        raise ValueError(
                            "Admission number already exists."
                        )

                    if existing["email"].lower() == email:
                        raise ValueError("Email already exists.")

            # Validate selected course
            course_id = int(request.form.get("course_id"))

            if not any(
                course["id"] == course_id for course in courses
            ):
                raise ValueError("Invalid course selected.")

            dob_value = request.form.get(
                "date_of_birth", ""
            ).strip()

            dob = date.fromisoformat(dob_value) if dob_value else None

            admission_year = int(
                request.form.get("admission_year")
            )

            status = request.form.get("status", "Active")

            if status not in ["Active", "Inactive"]:
                raise ValueError("Invalid status.")

            # Send updated student details to FastAPI
            response = requests.put(
                f"{API_BASE_URL}/students/{student_id}",
                json={
                    "admission_number": admission_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": email,
                    "phone": request.form.get("phone", "").strip() or None,
                    "gender": request.form.get("gender", "").strip() or None,
                    "date_of_birth": dob.isoformat() if dob else None,
                    "admission_year": admission_year,
                    "address": request.form.get("address", "").strip() or None,
                    "course_id": course_id,
                    "status": status
                },
                timeout=10
            )
            response.raise_for_status()

            flash("Student updated successfully.", "success")
            return redirect(url_for("student_list"))

        except ValueError as error:
            return render_template(
                "edit_student.html",
                student=student,
                courses=courses,
                error=str(error)
            )

        except requests.RequestException:
            return render_template(
                "edit_student.html",
                student=student,
                courses=courses,
                error="Unable to update student. Please try again."
            )

    return render_template(
        "edit_student.html",
        student=student,
        courses=courses
    )


# =====================================
# DELETE STUDENT
# =====================================
@app.route("/students/delete/<int:student_id>", methods=["POST"])
@admin_required
def delete_student(student_id):

    try:
        response = requests.delete(
            f"{API_BASE_URL}/students/{student_id}",
            timeout=10
        )

        if response.status_code == 404:
            return "Student not found", 404

        response.raise_for_status()

        flash("Student deleted successfully.", "success")

    except requests.RequestException:
        flash("Unable to delete student.", "error")

    return redirect(url_for("student_list"))


# Create database tables
# with app.app_context():

#     db.create_all()

#     print("Database tables created successfully!")


# Run application
if __name__ == "__main__":
    app.run(debug=True)




#student 