
from flask import Flask, render_template, request, redirect, session
import sqlite3

# Tools for safely storing and checking passwords
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Secret key for user sessions
app.secret_key = "driveeasy-secret-key-change-later"


# Connect to the SQLite database
def get_db_connection():
    connection = sqlite3.connect("driveeasy.db")
    connection.row_factory = sqlite3.Row
    return connection


# Create the users table
def create_database():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# Set up the database
create_database()


# Main car images
main_images = {
    "Compacte auto": "bmw-front.jpg",
    "Luxe sedan": "audi-front.jpg",
    "Ruime SUV": "mercedes-front.jpg"
}


# Open the homepage
@app.route("/")
def home():
    return render_template("index.html")


# Show details of the selected car
@app.route("/car/<car_name>")
def car_details(car_name):

    image_sets = {
        "Compacte auto": [
            "bmw-front.jpg",
            "bmw-rear.jpg",
            "bmw-side.jpg"
        ],
        "Luxe sedan": [
            "audi-front.jpg",
            "audi-rear.jpg"
        ],
        "Ruime SUV": [
            "mercedes-front.jpg",
            "mercedes-rear.jpg",
            "mercedes-side.jpg"
        ]
    }

    car_images = image_sets.get(car_name, [])

    if not car_images:
        return redirect("/")

    return render_template(
        "car_details.html",
        car_name=car_name,
        price=50,
        car_images=car_images
    )


# Register a new user
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Check that all fields are filled in
        if not name or not email or not password:
            return render_template(
                "register.html",
                error_message="Please fill in all fields."
            )

        # Hash the password before saving it
        hashed_password = generate_password_hash(password)

        connection = get_db_connection()

        try:
            # Save the new user
            connection.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )

            connection.commit()

        except sqlite3.IntegrityError:
            return render_template(
                "register.html",
                error_message="This email is already registered."
            )

        finally:
            connection.close()

        # Send the user to the login page
        return redirect("/login")

    return render_template("register.html")


# Log in an existing user
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        # Find the registered user
        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        # Check the password
        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect("/")

        # Show an error for incorrect details
        return render_template(
            "login.html",
            error_message="Incorrect email or password."
        )

    return render_template("login.html")


# Log out the current user
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# Handle the booking form
@app.route("/book", methods=["GET", "POST"])
def book():

    if request.method == "POST":

        # Get booking information
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        selected_car = request.form.get("car", "Compacte auto")
        start_date = request.form.get("start_date", "")
        end_date = request.form.get("end_date", "")

        # Check required fields
        if not name or not email or not start_date or not end_date:
            return render_template(
                "book.html",
                selected_car=selected_car,
                car_image=main_images.get(selected_car, "bmw-front.jpg"),
                error_message="Vul alle velden in."
            )

        # Check the booking dates
        if end_date <= start_date:
            return render_template(
                "book.html",
                selected_car=selected_car,
                car_image=main_images.get(selected_car, "bmw-front.jpg"),
                error_message="De inleverdatum moet na de ophaaldatum liggen."
            )

        # Show booking confirmation
        return render_template(
            "confirmation.html",
            name=name,
            selected_car=selected_car,
            start_date=start_date,
            end_date=end_date
        )

    # Get the selected car from the URL
    selected_car = request.args.get("car", "Compacte auto")

    return render_template(
        "book.html",
        selected_car=selected_car,
        car_image=main_images.get(selected_car, "bmw-front.jpg")
    )


# Run the Flask application
if __name__ == "__main__":
    app.run(debug=True)
