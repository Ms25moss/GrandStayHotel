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



@app.route("/edit-guest/<int:guest_id>", methods=["GET", "POST"])
def edit_guest(guest_id):
    connection = None
    cursor = None

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        gender = request.form.get("gender", "").strip() or None
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None
        nationality = request.form.get("nationality", "").strip() or None
        id_number = request.form.get("id_number", "").strip()

        if not first_name or not last_name or not phone or not id_number:
            flash("Please complete all required fields.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if len(first_name) > 50 or len(last_name) > 50:
            flash("Names must not exceed 50 characters.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if len(phone) > 20 or len(id_number) > 50:
            flash("Phone or identification number is too long.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if email and len(email) > 100:
            flash("Email address must not exceed 100 characters.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if nationality and len(nationality) > 50:
            flash("Nationality must not exceed 50 characters.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if not re.fullmatch(r"[0-9+()\-\s]+", phone):
            flash("Please enter a valid phone number.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if not 7 <= len(re.sub(r"\D", "", phone)) <= 15:
            flash("Phone number must contain between 7 and 15 digits.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        if gender and gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))

        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute("""
                UPDATE Guest
                SET FirstName = %s, LastName = %s, Gender = %s,
                    Phone = %s, Email = %s, Nationality = %s, IDNumber = %s
                WHERE GuestID = %s
            """, (first_name, last_name, gender, phone, email, nationality, id_number, guest_id))
            if cursor.rowcount == 0:
                connection.rollback()
                check_cursor = connection.cursor()
                check_cursor.execute("SELECT GuestID FROM Guest WHERE GuestID = %s", (guest_id,))
                exists = check_cursor.fetchone()
                check_cursor.close()
                if not exists:
                    flash("Guest record was not found.", "error")
                    return redirect(url_for("guests"))
                connection.commit()
                flash("No changes were made to this guest record.", "info")
                return redirect(url_for("guests"))
            connection.commit()
            flash("Guest details updated successfully.", "success")
            return redirect(url_for("guests"))
        except mysql.connector.IntegrityError:
            if connection:
                connection.rollback()
            flash("This email address or identification number is already registered to another guest.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        except Exception:
            if connection:
                connection.rollback()
            flash("An error occurred while updating the guest.", "error")
            return redirect(url_for("edit_guest", guest_id=guest_id))
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Guest WHERE GuestID = %s", (guest_id,))
        guest = cursor.fetchone()
        if not guest:
            flash("Guest record not found.", "error")
            return redirect(url_for("guests"))
        return render_template("edit_guest.html", guest=guest)
    except Exception:
        flash("Unable to load the guest record. Please try again.", "error")
        return redirect(url_for("guests"))
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/reservations", methods=["GET", "POST"])
def reservations():

    connection = None
    cursor = None

    if request.method == "POST":

        guest_id = request.form.get("guest_id", "").strip()
        room_id = request.form.get("room_id", "").strip()
        check_in = request.form.get("check_in_date", "").strip()
        check_out = request.form.get("check_out_date", "").strip()
        number_of_guests = request.form.get("number_of_guests", "").strip()
        special_requests = request.form.get("special_requests", "").strip()

        # Validate required fields
        if not all([guest_id, room_id, check_in, check_out, number_of_guests]):
            flash("Please complete all required reservation fields.", "error")
            return redirect(url_for("reservations", new=1))

        # Validate numeric IDs and guest count
        try:
            guest_id = int(guest_id)
            room_id = int(room_id)
            number_of_guests = int(number_of_guests)

            if guest_id <= 0 or room_id <= 0 or number_of_guests <= 0:
                raise ValueError

        except ValueError:
            flash("Please provide valid guest, room and guest numbers.", "error")
            return redirect(url_for("reservations", new=1))

        # Validate dates
        try:
            check_in_date = date.fromisoformat(check_in)
            check_out_date = date.fromisoformat(check_out)

            if check_out_date <= check_in_date:
                flash("Check-out date must be after check-in date.", "error")
                return redirect(url_for("reservations", new=1))

            if check_in_date < date.today():
                flash("Check-in date cannot be in the past.", "error")
                return redirect(url_for("reservations", new=1))

        except ValueError:
            flash("Please enter valid reservation dates.", "error")
            return redirect(url_for("reservations", new=1))

        try:
            connection = get_db_connection()
            connection.start_transaction()
            cursor = connection.cursor(dictionary=True)

            # Confirm guest and lock selected room
            cursor.execute(
                "SELECT GuestID FROM Guest WHERE GuestID = %s",
                (guest_id,)
            )
            guest = cursor.fetchone()

            cursor.execute("""
                SELECT RoomID, Capacity, RoomStatus
                FROM Room
                WHERE RoomID = %s
                FOR UPDATE
            """, (room_id,))

            room = cursor.fetchone()

            if not guest:
                connection.rollback()
                flash("The selected guest does not exist.", "error")
                return redirect(url_for("reservations", new=1))

            if not room:
                connection.rollback()
                flash("The selected room does not exist.", "error")
                return redirect(url_for("reservations", new=1))

            if room["RoomStatus"] != "Available":
                connection.rollback()
                flash("The selected room is not available.", "error")
                return redirect(url_for("reservations", new=1))

            # Check room capacity
            if number_of_guests > room["Capacity"]:
                connection.rollback()
                flash("Number of guests exceeds room capacity.", "error")
                return redirect(url_for("reservations", new=1))

            # Check overlapping reservations
            cursor.execute("""
                SELECT ReservationID
                FROM Reservation
                WHERE RoomID = %s
                  AND COALESCE(ReservationStatus, '') <> 'Cancelled'
                  AND CheckInDate < %s
                  AND CheckOutDate > %s
                LIMIT 1
            """, (room_id, check_out, check_in))

            conflict = cursor.fetchone()

            if conflict:
                connection.rollback()
                flash("This room already has a reservation for those dates.", "error")
                return redirect(url_for("reservations", new=1))

            # Insert reservation
            cursor.execute("""
                INSERT INTO Reservation
                (GuestID, RoomID, CheckInDate, CheckOutDate,
                 NumberOfGuests, SpecialRequests)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                guest_id, room_id, check_in, check_out,
                number_of_guests, special_requests or None
            ))

            connection.commit()
            flash("Reservation created successfully.", "success")
            return redirect(url_for("reservations"))

        except mysql.connector.Error:
            if connection:
                connection.rollback()

            flash("A database error occurred. Please try again.", "error")
            return redirect(url_for("reservations", new=1))

        except Exception:
            if connection:
                connection.rollback()

            flash("An unexpected error occurred while creating the reservation.", "error")
            return redirect(url_for("reservations", new=1))

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        search = request.args.get("search", "").strip()

        cursor.execute("""
            SELECT
                Reservation.*,
                CONCAT(Guest.FirstName, ' ', Guest.LastName) AS GuestName,
                EXISTS (
                    SELECT 1 FROM GuestStay
                    WHERE GuestStay.ReservationID = Reservation.ReservationID
                ) AS HasGuestStay,
                (Reservation.CheckInDate >= CURDATE()) AS IsCurrentOrUpcoming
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
            SELECT RoomID, RoomNumber, RoomType, RoomStatus, Capacity
            FROM Room
        """)
        rooms = cursor.fetchall()

        show_form = request.args.get("new") == "1"

        return render_template(
            "reservations.html",
            reservations=reservations,
            guests_list=guests,
            rooms_list=rooms,
            show_form=show_form,
            search=search
        )

    except mysql.connector.Error:
        flash("Unable to load reservation records. Please try again.", "error")
        return redirect(url_for("dashboard"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()



@app.route("/edit-reservation/<int:reservation_id>", methods=["GET", "POST"])
def edit_reservation(reservation_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        connection.start_transaction()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT ReservationID, ReservationStatus
            FROM Reservation WHERE ReservationID = %s FOR UPDATE
        """, (reservation_id,))
        current = cursor.fetchone()
        if not current:
            connection.rollback()
            flash("Reservation record not found.", "error")
            return redirect(url_for("reservations"))
        if current["ReservationStatus"] == "Cancelled":
            connection.rollback()
            flash("Cancelled reservations cannot be edited.", "error")
            return redirect(url_for("reservations"))
        cursor.execute("SELECT StayID FROM GuestStay WHERE ReservationID = %s LIMIT 1", (reservation_id,))
        if cursor.fetchone():
            connection.rollback()
            flash("This reservation cannot be edited because a guest stay record already exists.", "error")
            return redirect(url_for("reservations"))

        if request.method == "POST":
            guest_id = request.form.get("guest_id", "").strip()
            room_id = request.form.get("room_id", "").strip()
            check_in = request.form.get("check_in_date", "").strip()
            check_out = request.form.get("check_out_date", "").strip()
            number_of_guests = request.form.get("number_of_guests", "").strip()
            special_requests = request.form.get("special_requests", "").strip()
            if not all([guest_id, room_id, check_in, check_out, number_of_guests]):
                connection.rollback()
                flash("Please complete all required reservation fields.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            try:
                guest_id = int(guest_id)
                room_id = int(room_id)
                number_of_guests = int(number_of_guests)
                check_in_date = date.fromisoformat(check_in)
                check_out_date = date.fromisoformat(check_out)
                if guest_id <= 0 or room_id <= 0 or number_of_guests <= 0:
                    raise ValueError
            except ValueError:
                connection.rollback()
                flash("Please provide valid guest, room, dates and guest numbers.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            if check_out_date <= check_in_date:
                connection.rollback()
                flash("Check-out date must be after check-in date.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            if check_in_date < date.today():
                connection.rollback()
                flash("Check-in date cannot be in the past.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))

            cursor.execute("SELECT GuestID FROM Guest WHERE GuestID = %s", (guest_id,))
            guest = cursor.fetchone()
            cursor.execute("""
                SELECT RoomID, Capacity, RoomStatus FROM Room
                WHERE RoomID = %s FOR UPDATE
            """, (room_id,))
            room = cursor.fetchone()
            if not guest:
                connection.rollback()
                flash("The selected guest does not exist.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            if not room:
                connection.rollback()
                flash("The selected room does not exist.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            if room["RoomStatus"] != "Available":
                connection.rollback()
                flash("The selected room is not available.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            if number_of_guests > room["Capacity"]:
                connection.rollback()
                flash("Number of guests exceeds room capacity.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            cursor.execute("""
                SELECT ReservationID FROM Reservation
                WHERE RoomID = %s
                  AND ReservationID <> %s
                  AND COALESCE(ReservationStatus, '') <> 'Cancelled'
                  AND CheckInDate < %s AND CheckOutDate > %s
                LIMIT 1
            """, (room_id, reservation_id, check_out, check_in))
            if cursor.fetchone():
                connection.rollback()
                flash("This room already has another reservation for those dates.", "error")
                return redirect(url_for("edit_reservation", reservation_id=reservation_id))
            cursor.execute("""
                UPDATE Reservation
                SET GuestID = %s, RoomID = %s, CheckInDate = %s,
                    CheckOutDate = %s, NumberOfGuests = %s, SpecialRequests = %s
                WHERE ReservationID = %s
            """, (guest_id, room_id, check_in, check_out, number_of_guests, special_requests or None, reservation_id))
            connection.commit()
            flash("Reservation details updated successfully.", "success")
            return redirect(url_for("reservations"))

        cursor.execute("SELECT * FROM Reservation WHERE ReservationID = %s", (reservation_id,))
        reservation = cursor.fetchone()
        cursor.execute("SELECT GuestID, FirstName, LastName FROM Guest ORDER BY FirstName, LastName")
        guests_list = cursor.fetchall()
        cursor.execute("""
            SELECT RoomID, RoomNumber, RoomType, RoomStatus, Capacity
            FROM Room WHERE RoomStatus = 'Available' OR RoomID = %s
            ORDER BY RoomNumber
        """, (reservation["RoomID"],))
        rooms_list = cursor.fetchall()
        connection.commit()
        return render_template("edit_reservation.html", reservation=reservation,
                               guests_list=guests_list, rooms_list=rooms_list)
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        flash("A database error occurred while editing the reservation.", "error")
        return redirect(url_for("reservations"))
    except Exception:
        if connection:
            connection.rollback()
        flash("Unable to load or update this reservation. Please try again.", "error")
        return redirect(url_for("reservations"))
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/guest-stays", methods=["GET", "POST"])
def guest_stays():
    connection = None
    cursor = None
    search = request.args.get("search", "").strip()

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":
            action = request.form.get("action", "").strip()
            staff_id = request.form.get("staff_id", "").strip()

            if not staff_id.isdigit() or int(staff_id) <= 0:
                flash("Please select a valid staff member.", "error")
                return redirect(url_for("guest_stays"))

            staff_id = int(staff_id)

            cursor.execute("""
                SELECT StaffID
                FROM Staff
                WHERE StaffID = %s AND EmploymentStatus = 'Active'
            """, (staff_id,))
            staff_member = cursor.fetchone()

            if not staff_member:
                flash("The selected staff member is not active or does not exist.", "error")
                return redirect(url_for("guest_stays"))

            if action == "check_in":
                reservation_id = request.form.get("reservation_id", "").strip()
                if not reservation_id.isdigit() or int(reservation_id) <= 0:
                    flash("Please select a valid reservation.", "error")
                    return redirect(url_for("guest_stays"))

                reservation_id = int(reservation_id)
                cursor.execute("""
                    SELECT ReservationID, CheckInDate, CheckOutDate
                    FROM Reservation
                    WHERE ReservationID = %s
                      AND ReservationStatus = 'Confirmed'
                      AND CheckInDate <= CURDATE()
                      AND CheckOutDate >= CURDATE()
                    FOR UPDATE
                """, (reservation_id,))
                reservation = cursor.fetchone()

                if not reservation:
                    flash("Only confirmed reservations within their stay dates can be checked in.", "error")
                    return redirect(url_for("guest_stays"))

                cursor.execute(
                    "SELECT StayID FROM GuestStay WHERE ReservationID = %s",
                    (reservation_id,)
                )
                existing_stay = cursor.fetchone()

                if existing_stay:
                    flash("This reservation already has a guest stay record.", "error")
                    return redirect(url_for("guest_stays"))

                cursor.execute("""
                    INSERT INTO GuestStay
                        (ReservationID, ActualCheckIn, CheckedInBy, StayStatus)
                    VALUES (%s, NOW(), %s, 'Checked In')
                """, (reservation_id, staff_id))
                connection.commit()
                flash("Guest checked in successfully.", "success")

            elif action == "check_out":
                stay_id = request.form.get("stay_id", "").strip()
                if not stay_id.isdigit() or int(stay_id) <= 0:
                    flash("Please select a valid active guest stay.", "error")
                    return redirect(url_for("guest_stays"))

                stay_id = int(stay_id)
                cursor.execute("""
                    SELECT StayID
                    FROM GuestStay
                    WHERE StayID = %s AND ActualCheckOut IS NULL
                    FOR UPDATE
                """, (stay_id,))
                active_stay = cursor.fetchone()

                if not active_stay:
                    flash("This stay is already checked out or could not be found.", "error")
                    return redirect(url_for("guest_stays"))

                cursor.execute("""
                    UPDATE GuestStay
                    SET ActualCheckOut = NOW(),
                        CheckedOutBy = %s,
                        StayStatus = 'Checked Out'
                    WHERE StayID = %s AND ActualCheckOut IS NULL
                """, (staff_id, stay_id))
                connection.commit()
                flash("Guest checked out successfully.", "success")

            else:
                flash("Invalid guest stay action.", "error")

            return redirect(url_for("guest_stays"))

        cursor.execute("""
            SELECT
                GuestStay.StayID AS GuestStayID,
                CONCAT(Guest.FirstName, ' ', Guest.LastName) AS GuestName,
                Reservation.ReservationID,
                GuestStay.ActualCheckIn AS ActualArrival,
                GuestStay.ActualCheckOut AS ActualDeparture,
                GuestStay.StayStatus,
                CONCAT(CheckInStaff.FirstName, ' ', CheckInStaff.LastName) AS CheckedInByName,
                CONCAT(CheckOutStaff.FirstName, ' ', CheckOutStaff.LastName) AS CheckedOutByName
            FROM GuestStay
            JOIN Reservation ON GuestStay.ReservationID = Reservation.ReservationID
            JOIN Guest ON Reservation.GuestID = Guest.GuestID
            JOIN Staff AS CheckInStaff ON GuestStay.CheckedInBy = CheckInStaff.StaffID
            LEFT JOIN Staff AS CheckOutStaff ON GuestStay.CheckedOutBy = CheckOutStaff.StaffID
            WHERE CAST(GuestStay.StayID AS CHAR) LIKE %s
               OR Guest.FirstName LIKE %s
               OR Guest.LastName LIKE %s
            ORDER BY GuestStay.StayID
        """, (f"%{search}%", f"%{search}%", f"%{search}%"))
        stays = cursor.fetchall()

        cursor.execute("""
            SELECT
                Reservation.ReservationID,
                CONCAT(Guest.FirstName, ' ', Guest.LastName) AS GuestName,
                Room.RoomNumber,
                Reservation.CheckInDate,
                Reservation.CheckOutDate
            FROM Reservation
            JOIN Guest ON Reservation.GuestID = Guest.GuestID
            JOIN Room ON Reservation.RoomID = Room.RoomID
            WHERE Reservation.ReservationStatus = 'Confirmed'
              AND Reservation.CheckInDate <= CURDATE()
              AND Reservation.CheckOutDate >= CURDATE()
              AND NOT EXISTS (
                  SELECT 1 FROM GuestStay
                  WHERE GuestStay.ReservationID = Reservation.ReservationID
              )
            ORDER BY Reservation.CheckInDate
        """)
        checkin_reservations = cursor.fetchall()

        cursor.execute("""
            SELECT
                GuestStay.StayID,
                CONCAT(Guest.FirstName, ' ', Guest.LastName) AS GuestName,
                Reservation.ReservationID
            FROM GuestStay
            JOIN Reservation ON GuestStay.ReservationID = Reservation.ReservationID
            JOIN Guest ON Reservation.GuestID = Guest.GuestID
            WHERE GuestStay.ActualCheckOut IS NULL
            ORDER BY GuestStay.ActualCheckIn
        """)
        checkout_stays = cursor.fetchall()

        cursor.execute("""
            SELECT StaffID, FirstName, LastName, JobTitle
            FROM Staff
            WHERE EmploymentStatus = 'Active'
            ORDER BY FirstName, LastName
        """)
        active_staff = cursor.fetchall()

        return render_template(
            "guest_stays.html",
            stays=stays,
            search=search,
            checkin_reservations=checkin_reservations,
            checkout_stays=checkout_stays,
            active_staff=active_staff
        )

    except mysql.connector.Error:
        if connection:
            connection.rollback()
        flash("A database error occurred while processing guest stays. Please try again.", "error")
        return redirect(url_for("guest_stays"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/invoices")
def invoices():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            Invoice.*,
            CONCAT(Guest.FirstName, ' ', Guest.LastName) AS GuestName,
            Reservation.ReservationID
        FROM Invoice
        JOIN GuestStay ON Invoice.StayID = GuestStay.StayID
        JOIN Reservation ON GuestStay.ReservationID = Reservation.ReservationID
        JOIN Guest ON Reservation.GuestID = Guest.GuestID
        ORDER BY Invoice.InvoiceID
    """)
    invoices = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("invoices.html", invoices=invoices)



@app.route("/payments")
def payments():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    search = request.args.get("search", "").strip()

    cursor.execute("""
        SELECT
            Payment.*,
            CONCAT(Guest.FirstName, ' ', Guest.LastName) AS GuestName
        FROM Payment
        JOIN Invoice ON Payment.InvoiceID = Invoice.InvoiceID
        JOIN GuestStay ON Invoice.StayID = GuestStay.StayID
        JOIN Reservation ON GuestStay.ReservationID = Reservation.ReservationID
        JOIN Guest ON Reservation.GuestID = Guest.GuestID
        WHERE CAST(Payment.PaymentID AS CHAR) LIKE %s
           OR CAST(Payment.InvoiceID AS CHAR) LIKE %s
           OR Guest.FirstName LIKE %s
           OR Guest.LastName LIKE %s
        ORDER BY Payment.PaymentID
    """, (
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%"
    ))
    payments = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("payments.html", payments=payments, search=search)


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


@app.route("/confirm-reservation/<int:reservation_id>", methods=["POST"])
def confirm_reservation(reservation_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT ReservationStatus FROM Reservation WHERE ReservationID = %s", (reservation_id,))
        reservation = cursor.fetchone()

        if reservation is None:
            flash("Reservation not found.", "error")
        elif reservation[0] != "Pending":
            flash("Only pending reservations can be confirmed.", "error")
        else:
            cursor.execute("""
                UPDATE Reservation
                SET ReservationStatus = 'Confirmed'
                WHERE ReservationID = %s AND ReservationStatus = 'Pending'
            """, (reservation_id,))
            connection.commit()
            flash("Reservation confirmed successfully.", "success")
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        flash("Unable to confirm reservation. Please try again.", "error")
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
    return redirect(url_for("reservations"))


@app.route("/cancel-reservation/<int:reservation_id>", methods=["POST"])
def cancel_reservation(reservation_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT ReservationStatus
            FROM Reservation
            WHERE ReservationID = %s
        """, (reservation_id,))

        reservation = cursor.fetchone()

        if reservation is None:
            flash("Reservation not found.", "error")

        elif reservation[0] == "Cancelled":
            flash("This reservation is already cancelled.", "error")

        else:
            cursor.execute("""
                UPDATE Reservation
                SET ReservationStatus = 'Cancelled'
                WHERE ReservationID = %s
            """, (reservation_id,))

            connection.commit()
            flash("Reservation cancelled successfully.", "success")

    except mysql.connector.Error:
        if connection:
            connection.rollback()

        flash("Database error. Reservation could not be cancelled.", "error")

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return redirect(url_for("reservations"))
