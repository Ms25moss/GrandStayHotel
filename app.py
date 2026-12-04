from datetime import datetime, date
import os
import re
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash
from db import get_db_connection

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM Room")
    total_rooms = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Guest")
    total_guests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Reservation")
    total_reservations = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Staff")
    total_staff = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return render_template(
        "dashboard.html",
        total_rooms=total_rooms,
        total_guests=total_guests,
        total_reservations=total_reservations,
        total_staff=total_staff
    )

@app.route("/rooms")
def rooms():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Room")
    rooms = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("rooms.html", rooms=rooms)


@app.route("/guests")
def guests():
    search = request.args.get("search", "")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM Guest
        WHERE FirstName LIKE %s
        OR LastName LIKE %s
        OR Phone LIKE %s
        OR IDNumber LIKE %s
    """, (
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%"
    ))

    guests = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("guests.html", guests=guests, search=search)



@app.route("/add-guest", methods=["GET", "POST"])
def add_guest():
    if request.method == "POST":

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        gender = request.form.get("gender", "").strip() or None
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None
        nationality = request.form.get("nationality", "").strip() or None
        id_number = request.form.get("id_number", "").strip()

        # Check required fields
        if not first_name or not last_name or not phone or not id_number:
            flash("Please complete all required fields.", "error")
            return redirect(url_for("add_guest"))

        # Check field lengths
        if len(first_name) > 50 or len(last_name) > 50:
            flash("Names must not exceed 50 characters.", "error")
            return redirect(url_for("add_guest"))

        if len(phone) > 20 or len(id_number) > 50:
            flash("Phone or identification number is too long.", "error")
            return redirect(url_for("add_guest"))

        if email and len(email) > 100:
            flash("Email address must not exceed 100 characters.", "error")
            return redirect(url_for("add_guest"))

        if nationality and len(nationality) > 50:
            flash("Nationality must not exceed 50 characters.", "error")
            return redirect(url_for("add_guest"))

        # Validate phone number
        if not re.fullmatch(r"[0-9+()\-\s]+", phone):
            flash("Please enter a valid phone number.", "error")
            return redirect(url_for("add_guest"))

        if not 7 <= len(re.sub(r"\D", "", phone)) <= 15:
            flash("Phone number must contain between 7 and 15 digits.", "error")
            return redirect(url_for("add_guest"))

        # Validate email format
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("add_guest"))

        # Validate gender
        if gender and gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.", "error")
            return redirect(url_for("add_guest"))

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO Guest
                (FirstName, LastName, Gender, Phone, Email, Nationality, IDNumber)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                first_name, last_name, gender, phone,
                email, nationality, id_number
            ))

            connection.commit()
            flash("Guest registered successfully.", "success")
            return redirect(url_for("guests"))

        except mysql.connector.IntegrityError:
            if connection:
                connection.rollback()

            flash(
                "This email address or identification number is already registered.",
                "error"
            )
            return redirect(url_for("add_guest"))

        except Exception:
            if connection:
                connection.rollback()

            flash("An error occurred while registering the guest.", "error")
            return redirect(url_for("add_guest"))

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template("add_guest.html")

@app.route("/reservations", methods=["GET", "POST"])
def reservations():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        guest_id = request.form["guest_id"]
        room_id = request.form["room_id"]
        check_in = request.form["check_in"]
        check_out = request.form["check_out"]
        number_of_guests = request.form["number_of_guests"]
        special_requests = request.form["special_requests"]

        cursor.execute("""
            INSERT INTO Reservation
            (GuestID, RoomID, CheckInDate, CheckOutDate,
             NumberOfGuests, SpecialRequests)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            guest_id, room_id, check_in, check_out,
            number_of_guests, special_requests
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("reservations"))

    search = request.args.get("search", "")

    cursor.execute("""
        SELECT Reservation.*, Guest.FirstName, Guest.LastName
        FROM Reservation
        JOIN Guest ON Reservation.GuestID = Guest.GuestID
        WHERE CAST(Reservation.ReservationID AS CHAR) LIKE %s
           OR Guest.FirstName LIKE %s
           OR Guest.LastName LIKE %s
    """, (
        f"%{search}%",
        f"%{search}%",
        f"%{search}%"
    ))

    reservations = cursor.fetchall()

    cursor.execute("""
        SELECT GuestID, FirstName, LastName
        FROM Guest
    """)
    guests = cursor.fetchall()

    cursor.execute("""
        SELECT RoomID, RoomNumber, RoomType, RoomStatus
        FROM Room
    """)
    rooms = cursor.fetchall()

    cursor.close()
    connection.close()

    show_form = request.args.get("new") == "1"

    return render_template(
        "reservations.html",
        reservations=reservations,
        guests=guests,
        rooms=rooms,
        show_form=show_form,
        search=search
    )

@app.route("/guest-stays")
def guest_stays():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM GuestStay")
    guest_stays = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("guest_stays.html", guest_stays=guest_stays) 


@app.route("/invoices")
def invoices():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Invoice")
    invoices = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("invoices.html", invoices=invoices)



@app.route("/payments")
def payments():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Payment")
    payments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("payments.html", payments=payments)



@app.route("/housekeeping")
def housekeeping():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Housekeeping")
    housekeeping_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "housekeeping.html",
        housekeeping_records=housekeeping_records
    )


@app.route("/maintenance")
def maintenance():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Maintenance")
    maintenance_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "maintenance.html",
        maintenance_records=maintenance_records
    )


@app.route("/staff")
def staff():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Staff")
    staff_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("staff.html", staff_records=staff_records)


@app.route("/departments")
def departments():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM Department")
    department_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "departments.html",
        department_records=department_records
    )


@app.route("/cancel-reservation/<int:reservation_id>", methods=["POST"])
def cancel_reservation(reservation_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE Reservation
        SET ReservationStatus = 'Cancelled'
        WHERE ReservationID = %s
    """, (reservation_id,))

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for("reservations"))

if __name__ == "__main__":
    app.run(debug=False)
