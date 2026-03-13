from flask import Flask, render_template, request, redirect, session, url_for
from flask_mysqldb import MySQL
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.secret_key = "supersecretkey"


# ============================
# MySQL Configuration
# ============================

app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = "Admin@123"
app.config["MYSQL_DB"] = "flask_auth"

mysql = MySQL(app)
bcrypt = Bcrypt(app)



# ============================
# HOME PAGE
# ============================

@app.route('/')
def home():
    return render_template("index.html")


@app.route('/appointment', methods=["GET","POST"])
def appointment():

    if request.method == "POST":

        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        gender = request.form["gender"]
        age = request.form["age"]
        phone = request.form["phone"]
        date = request.form["date"]
        time = request.form["time"]
        message = request.form["message"]

        cur = mysql.connection.cursor()

        cur.execute("""
            INSERT INTO appointments
            (first_name,last_name,gender,age,phone,appointment_date,appointment_time,message)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """,(first_name,last_name,gender,age,phone,date,time,message))

        mysql.connection.commit()
        cur.close()

        return render_template("appointment.html", success=True)

    return render_template("appointment.html")

@app.route('/submit_contact', methods=["POST"])
def submit_contact():

    name = request.form["name"]
    email = request.form["email"]
    subject = request.form["subject"]
    message = request.form["message"]

    cur = mysql.connection.cursor()

    cur.execute("""
        INSERT INTO contact_messages (name,email,subject,message)
        VALUES (%s,%s,%s,%s)
    """,(name,email,subject,message))

    mysql.connection.commit()
    cur.close()

    return redirect(url_for("home", success=1))



# ============================
# REGISTER
# ============================

@app.route('/register', methods=["GET","POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]

        password = bcrypt.generate_password_hash(
            request.form["password"]
        ).decode('utf-8')

        try:
            cur = mysql.connection.cursor()

            cur.execute(
                "INSERT INTO users (name,email,password) VALUES (%s,%s,%s)",
                (name,email,password)
            )

            mysql.connection.commit()
            cur.close()

            return redirect(url_for("login"))

        except Exception as e:
            return f"Error: {e}"

    return render_template("register.html")


# ============================
# LOGIN
# ============================

@app.route('/login', methods=["GET","POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        cur = mysql.connection.cursor()

        cur.execute("SELECT * FROM users WHERE email=%s",(email,))
        user = cur.fetchone()

        cur.close()

        if user and bcrypt.check_password_hash(user[3], password):

            session["user"] = user[1]

            # After login → services page
            return redirect(url_for("services"))

        else:
            return "Invalid Email or Password"

    return render_template("login.html")


# ============================
# SERVICES (Protected)
# ============================

@app.route('/services')
def services():

    if "user" not in session:
        return redirect(url_for("login"))

    cur = mysql.connection.cursor()

    cur.execute("SELECT symptom_name FROM symptoms")

    data = cur.fetchall()

    cur.close()

    symptoms = [row[0] for row in data]

    return render_template(
        "services.html",
        symptoms=symptoms,
        name=session["user"]
    )


# ============================
# DISEASE PREDICTION
# ============================


@app.route('/check', methods=['POST'])
def check():

    # Check if user logged in
    if "user" not in session:
        return redirect(url_for("login"))

    user = session.get('user')

    # Get selected symptoms
    selected_symptoms = request.form.getlist('symptoms')

    if not selected_symptoms:
        return "Please select at least one symptom"

    cur = mysql.connection.cursor()

    # Create placeholders for SQL query
    format_strings = ','.join(['%s'] * len(selected_symptoms))

    query = f"""
        SELECT d.id, d.disease_name, d.description
        FROM diseases d
        JOIN disease_symptoms ds ON d.id = ds.disease_id
        JOIN symptoms s ON s.id = ds.symptom_id
        WHERE s.symptom_name IN ({format_strings})
        GROUP BY d.id
        HAVING COUNT(DISTINCT s.id) = %s
    """

    cur.execute(query, (*selected_symptoms, len(selected_symptoms)))

    diseases = cur.fetchall()

    results = []

    for disease in diseases:

        disease_id = disease[0]
        disease_name = disease[1]
        description = disease[2]

        # Fetch precautions
        cur.execute(
            "SELECT precaution FROM precautions WHERE disease_id=%s",
            (disease_id,)
        )

        precautions = [row[0] for row in cur.fetchall()]

        results.append({
            "name": disease_name,
            "description": description,
            "precautions": precautions
        })

    cur.close()

    return render_template(
        "result.html",
        results=results,
        user=user,
    )



# ============================
# LOGOUT
# ============================

@app.route('/logout')
def logout():

    session.pop("user", None)

    return redirect(url_for("home"))


# ============================
# RUN APP
# ============================

if __name__ == "__main__":
    app.run(debug=True)