from datetime import date, timedelta

# ---------- Settings ----------
MAX_NIGHTS = 30                    # longest stay allowed
LONG_STAY, DISCOUNT = 7, 0.10      # 7+ nights get 10% off
FREE_CANCEL_DAYS = 2               # cancel this many days ahead (or more) = free
ROOM_TYPES = {"Single": 1, "Double": 2, "Suite": 4}   # room type -> guests it sleeps
MAX_GUESTS = max(ROOM_TYPES.values())
ACTIVE = ("Confirmed", "Checked-in")                   # statuses that hold a room
TODAY = date.today()

# ---------- Data ----------
rooms = []       # LIST: one dictionary per room
bookings = {}    # DICTIONARY: booking ID -> booking dictionary


# ---------- Input helpers (every user entry goes through these) ----------
def get_text(prompt):
    while True:
        text = input(prompt).strip()
        if text:
            return text
        print("  ! Cannot be empty.")

def get_number(prompt, low, high, kind=int):
    """Ask for an int (or a float if kind=float) between low and high until it is valid."""
    while True:
        try:
            number = kind(input(prompt).strip())
        except ValueError:
            print("  ! Please enter a valid number.")
            continue
        if low <= number <= high:
            return number
        print(f"  ! Must be between {low} and {high}.")

def ask_yes_no(question):
    while True:
        answer = input(question + " (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("  ! Please answer y or n.")

def get_date(prompt):
    while True:
        try:
            return date.fromisoformat(input(prompt).strip())
        except ValueError:
            print("  ! Use the format YYYY-MM-DD (example 2026-12-25).")

def get_phone(prompt):
    while True:
        phone = get_text(prompt)
        digits = phone.replace("-", "").replace(" ", "").replace("+", "")
        if digits.isdigit() and 7 <= len(digits) <= 15:
            return phone
        print("  ! Enter a valid phone number (7-15 digits).")


# ---------- Helper functions ----------
def find_room(number):
    for room in rooms:
        if room["number"] == number:
            return room
    return None

def count_nights(check_in, check_out):
    return (check_out - check_in).days

def ask_dates():
    """Ask for check-in and check-out. Returns (check_in, check_out), or None if not allowed."""
    check_in = get_date("Check-in  (YYYY-MM-DD): ")
    check_out = get_date("Check-out (YYYY-MM-DD): ")
    if check_in < TODAY:
        print(f"  ! Check-in cannot be in the past (today is {TODAY}).")
    elif check_out <= check_in:
        print("  ! Check-out must be after check-in.")
    elif count_nights(check_in, check_out) > MAX_NIGHTS:
        print(f"  ! Maximum stay is {MAX_NIGHTS} nights.")
    else:
        return check_in, check_out
    return None

def has_overlap(field, value, check_in, check_out, ignore_id=None):
    """True if an active booking for this room (field="room") or guest (field="guest")
    overlaps the dates. Two stays overlap when each one starts before the other ends."""
    for b in bookings.values():
        if (b[field] == value and b["id"] != ignore_id and b["status"] in ACTIVE
                and check_in < b["check_out"] and b["check_in"] < check_out):
            return True
    return False

def find_free_rooms(check_in, check_out, guests, max_price=100000):
    """Rooms that are big enough, free on these dates and within the price limit (cheapest first)."""
    free = []
    for room in rooms:
        if (room["capacity"] >= guests and room["price"] <= max_price
                and not has_overlap("room", room["number"], check_in, check_out)):
            free.append(room)
    return sorted(free, key=lambda r: r["price"])

def calculate_total(price, nights):
    discount = DISCOUNT if nights >= LONG_STAY else 0
    return round(price * nights * (1 - discount), 2)

def create_room(number, room_type, price):
    rooms.append({"number": number, "type": room_type, "capacity": ROOM_TYPES[room_type], "price": price})

def create_booking(name, phone, room, check_in, check_out, guests):
    booking_id = f"BK{len(bookings) + 1:03d}"      # bookings are never deleted, so IDs stay unique
    bookings[booking_id] = {
        "id": booking_id, "guest": name, "phone": phone, "room": room["number"], "type": room["type"],
        "rate": room["price"],                     # price per night, locked in when booked
        "check_in": check_in, "check_out": check_out, "guests": guests, "status": "Confirmed",
        "total": calculate_total(room["price"], count_nights(check_in, check_out)), "fee": 0.0}
    return bookings[booking_id]

def ask_booking():
    """Ask for a booking ID. Returns the booking, or None (with a message) if it doesn't exist."""
    booking = bookings.get(input("Booking ID (e.g. BK001): ").strip().upper())
    if booking is None:
        print("  ! No booking with that ID.")
    return booking

def print_rooms(room_list):
    print(f"\n{'Room':<6}{'Type':<9}{'Sleeps':<8}Price/night")
    for r in room_list:
        print(f"{r['number']:<6}{r['type']:<9}{r['capacity']:<8}${r['price']:.2f}")

def print_bookings(booking_list):
    print(f"\n{'ID':<7}{'Guest':<16}{'Room':<6}{'Check-in':<12}{'Check-out':<12}{'Nights':<8}{'Status':<13}Total")
    for b in booking_list:
        print(f"{b['id']:<7}{b['guest'][:14]:<16}{b['room']:<6}{str(b['check_in']):<12}{str(b['check_out']):<12}"
              f"{count_nights(b['check_in'], b['check_out']):<8}{b['status']:<13}${b['total']:.2f}")


# ---------- Menu actions ----------
def view_rooms():
    print("\n--- All Rooms ---")
    if not rooms:
        print("  No rooms yet. Add some in option 8.")
        return
    print("Sort by: 1) Room number  2) Price low-high  3) Price high-low  4) Capacity")
    choice = get_number("Choice: ", 1, 4)
    field = ["number", "price", "price", "capacity"][choice - 1]
    print_rooms(sorted(rooms, key=lambda r: r[field], reverse=choice in (3, 4)))

def search_rooms():
    print("\n--- Search Available Rooms ---")
    if not rooms:
        print("  No rooms yet.")
        return
    dates = ask_dates()
    if dates is None:
        return
    check_in, check_out = dates
    guests = get_number(f"Guests (1-{MAX_GUESTS}): ", 1, MAX_GUESTS)
    limit = 100000
    if ask_yes_no("Set a maximum price per night?"):
        limit = get_number("Maximum price per night: ", 1, 100000, float)
    free = find_free_rooms(check_in, check_out, guests, limit)
    nights = count_nights(check_in, check_out)
    print(f"\nAvailable rooms: {len(free)} for {nights} night(s)")
    if free:
        print_rooms(free)
        print(f"  Cheapest: room {free[0]['number']} - total ${calculate_total(free[0]['price'], nights):.2f}")
    else:
        print("  No rooms match. Try other dates, fewer guests or a higher price limit.")

def make_booking():
    print("\n--- Make a Booking ---")
    if not rooms:
        print("  ! No rooms yet. Add rooms in option 8 first.")
        return
    name = get_text("Guest name: ").title()
    phone = get_phone("Phone: ")
    dates = ask_dates()
    if dates is None:
        return
    check_in, check_out = dates
    guests = get_number(f"Guests (1-{MAX_GUESTS}): ", 1, MAX_GUESTS)

    if has_overlap("guest", name, check_in, check_out):           # rule: no double booking by one guest
        print(f"  ! Rejected: {name} already has a booking on these dates.")
        return
    free = find_free_rooms(check_in, check_out, guests)
    if not free:
        print("  ! No room is free for those dates and that many guests.")
        return
    nights = count_nights(check_in, check_out)
    print(f"\nRooms available for {nights} night(s):")
    print_rooms(free)
    number = get_number("\nRoom number to book: ", 1, 9999)
    room = None
    for candidate in free:
        if candidate["number"] == number:
            room = candidate
    if room is None:
        print("  ! That room is not in the list. Booking cancelled.")
        return

    print(f"\n  Room {number}: {nights} night(s) x ${room['price']:.2f}")
    if nights >= LONG_STAY:
        print(f"  Long-stay discount: {DISCOUNT * 100:.0f}% off")
    print(f"  Total: ${calculate_total(room['price'], nights):.2f}")
    if ask_yes_no("Confirm booking?"):
        booking = create_booking(name, phone, room, check_in, check_out, guests)
        print(f"  Booking confirmed! ID: {booking['id']}")
    else:
        print("  Booking not made.")

def view_bookings():
    print("\n--- View Bookings ---")
    if not bookings:
        print("  No bookings yet.")
        return
    statuses = ["All", "Confirmed", "Checked-in", "Checked-out", "Cancelled"]
    print("Show: 1) All  2) Confirmed  3) Checked-in  4) Checked-out  5) Cancelled")
    wanted = statuses[get_number("Filter: ", 1, 5) - 1]
    print("Sort by: 1) Check-in date  2) Guest name  3) Total (highest first)")
    sort_choice = get_number("Sort: ", 1, 3)
    field = ["check_in", "guest", "total"][sort_choice - 1]

    chosen, value = [], 0
    for b in bookings.values():
        if wanted == "All" or b["status"] == wanted:
            chosen.append(b)
            value += b["total"]
    if not chosen:
        print(f"  No bookings with status '{wanted}'.")
        return
    chosen.sort(key=lambda b: b[field], reverse=(sort_choice == 3))
    print_bookings(chosen)
    print(f"\n  Bookings shown: {len(chosen)}   Combined value: ${value:.2f}")

def modify_booking():
    print("\n--- Modify a Booking ---")
    b = ask_booking()
    if b is None:
        return
    if b["status"] != "Confirmed":
        print(f"  ! Only confirmed bookings can be changed (this one is {b['status']}).")
        return
    print_bookings([b])
    print("\n  1. Change dates   2. Change guests   3. Change phone")
    choice = get_number("Choice: ", 1, 3)
    if choice == 1:
        dates = ask_dates()
        if dates is None:
            return
        check_in, check_out = dates
        if has_overlap("room", b["room"], check_in, check_out, b["id"]):
            print(f"  ! Rejected: room {b['room']} is not free on those dates.")
        elif has_overlap("guest", b["guest"], check_in, check_out, b["id"]):
            print("  ! Rejected: this guest has another booking on those dates.")
        else:
            b["check_in"], b["check_out"] = check_in, check_out
            b["total"] = calculate_total(b["rate"], count_nights(check_in, check_out))
            print(f"  Dates updated. New total: ${b['total']:.2f}")
    elif choice == 2:
        capacity = ROOM_TYPES[b["type"]]
        b["guests"] = get_number(f"New number of guests (1-{capacity}): ", 1, capacity)
        print("  Guests updated.")
    else:
        b["phone"] = get_phone("New phone: ")
        print("  Phone updated.")

def cancel_booking():
    print("\n--- Cancel a Booking ---")
    b = ask_booking()
    if b is None:
        return
    if b["status"] != "Confirmed":
        print(f"  ! Cannot cancel: this booking is {b['status']}.")
        return
    days_ahead = (b["check_in"] - TODAY).days            # policy: free if far enough ahead
    if days_ahead >= FREE_CANCEL_DAYS:
        fee = 0.0
        print(f"  Check-in is {days_ahead} day(s) away - free cancellation.")
    else:
        fee = min(b["rate"], b["total"])                 # otherwise the first night is charged
        print(f"  Check-in is less than {FREE_CANCEL_DAYS} days away - fee of one night (${fee:.2f}).")
    if ask_yes_no(f"Cancel booking {b['id']} for {b['guest']}?"):
        b["status"], b["fee"] = "Cancelled", fee
        print("  Booking cancelled. The room is free again.")
    else:
        print("  Cancellation aborted.")

def check_in_out():
    print("\n--- Check-in / Check-out ---")
    print("  1. Check in   2. Check out")
    choice = get_number("Choice: ", 1, 2)
    b = ask_booking()
    if b is None:
        return
    if choice == 1:
        if b["status"] != "Confirmed":
            print(f"  ! Cannot check in: booking is {b['status']}.")
        elif TODAY < b["check_in"]:
            print(f"  ! Too early: this guest arrives on {b['check_in']}.")
        elif TODAY >= b["check_out"]:
            print("  ! This stay period has already ended.")
        else:
            b["status"] = "Checked-in"
            print(f"  {b['guest']} checked in to room {b['room']}. Enjoy the stay!")
    elif b["status"] != "Checked-in":
        print(f"  ! Cannot check out: booking is {b['status']}.")
    else:
        extra = max(0, (TODAY - b["check_out"]).days)    # nights past the planned check-out
        b["total"] = round(b["total"] + extra * b["rate"], 2)
        b["status"] = "Checked-out"
        print(f"  {b['guest']} checked out of room {b['room']}.")
        if extra > 0:
            print(f"  Late stay: {extra} extra night(s) charged.")
        print(f"  Final bill: ${b['total']:.2f}")

def manage_rooms():
    print("\n--- Manage Rooms ---")
    print("  1. Add a room   2. Change price   3. Remove a room")
    choice = get_number("Choice: ", 1, 3)
    number = get_number("Room number (1-9999): ", 1, 9999)
    room = find_room(number)
    if choice == 1:
        if room is not None:                             # rule: room numbers must be unique
            print(f"  ! Room {number} already exists.")
            return
        types = list(ROOM_TYPES)
        for index, name in enumerate(types, start=1):
            print(f"    {index}. {name} (sleeps {ROOM_TYPES[name]})")
        room_type = types[get_number("Type: ", 1, len(types)) - 1]
        create_room(number, room_type, get_number("Price per night: ", 1, 100000, float))
        print(f"  Room {number} ({room_type}) added.")
    elif room is None:
        print("  ! No room with that number.")
    elif choice == 2:
        room["price"] = get_number(f"New price (now {room['price']:.2f}): ", 1, 100000, float)
        print("  Price updated. Existing bookings keep the price they were booked at.")
    elif has_overlap("room", number, TODAY, date.max):   # rule: can't remove a room with active bookings
        print(f"  ! Cannot remove room {number}: it has active bookings.")
    elif ask_yes_no(f"Really remove room {number}?"):
        rooms.remove(room)
        print("  Room removed.")
    else:
        print("  Removal cancelled.")

def show_report():
    print("\n=========== HOTEL REPORT ===========")
    print(f"Date: {TODAY}   Rooms: {len(rooms)}   Bookings: {len(bookings)}")
    if not bookings:
        print("No bookings yet.")
        return
    by_status, by_type, by_room = {}, {}, {}             # three counting dictionaries
    earned = expected = live = live_total = live_nights = 0
    for b in bookings.values():
        by_status[b["status"]] = by_status.get(b["status"], 0) + 1
        if b["status"] == "Cancelled":
            earned += b["fee"]                           # a cancelled booking only earns its fee
            continue
        if b["status"] == "Checked-out":
            earned += b["total"]
        else:
            expected += b["total"]
        live += 1
        live_total += b["total"]
        live_nights += count_nights(b["check_in"], b["check_out"])
        by_type[b["type"]] = by_type.get(b["type"], 0) + b["total"]
        by_room[b["room"]] = by_room.get(b["room"], 0) + 1

    print("\nBookings by status:")
    for status, count in by_status.items():
        print(f"  {status:<12}{count}")
    print(f"\nRevenue earned (checked-out + cancellation fees): ${earned:.2f}")
    print(f"Revenue expected (confirmed + checked-in): ${expected:.2f}")
    if live > 0:
        busiest = max(by_room, key=by_room.get)
        print(f"Average stay: {live_nights / live:.1f} night(s)   Average booking value: ${live_total / live:.2f}")
        print(f"Most booked room: {busiest} ({by_room[busiest]} booking(s))")
        print("Booked value by room type:")
        for room_type, value in by_type.items():
            print(f"  {room_type:<10}${value:.2f}")
    if rooms:
        tonight = 0
        for room in rooms:
            if has_overlap("room", room["number"], TODAY, TODAY + timedelta(days=1)):
                tonight += 1
        print(f"\nTonight's occupancy: {tonight}/{len(rooms)} rooms ({tonight / len(rooms) * 100:.0f}%)")
    arrivals = []                                        # guests arriving in the next 7 days
    for b in bookings.values():
        if b["status"] == "Confirmed" and TODAY <= b["check_in"] <= TODAY + timedelta(days=7):
            arrivals.append(b)
    arrivals.sort(key=lambda b: b["check_in"])
    print(f"Arrivals in the next 7 days: {len(arrivals)}")
    for b in arrivals:
        print(f"  - {b['check_in']}: {b['guest']} -> room {b['room']} ({b['id']})")

def load_sample_data():
    for number, room_type, price in [(101, "Single", 60), (102, "Single", 60), (201, "Double", 95),
                                     (202, "Double", 95), (203, "Double", 100), (301, "Suite", 180),
                                     (302, "Suite", 220)]:
        create_room(number, room_type, price)
    day = timedelta(days=1)
    create_booking("Alice Tan", "555-0101", find_room(201), TODAY, TODAY + 3 * day, 2)              
    create_booking("Ben Carter", "555-0102", find_room(101), TODAY + 2 * day, TODAY + 9 * day, 1)
    create_booking("Carla Gomez", "555-0103", find_room(301), TODAY + 5 * day, TODAY + 7 * day, 3)
    create_booking("Diana Wu", "555-0104", find_room(202), TODAY - 4 * day, TODAY - day, 2)["status"] = "Checked-out"
    print("  Sample data loaded: 7 rooms and 4 bookings.")


# ---------- Main program ----------
MENU = [("View all rooms", view_rooms), ("Search available rooms", search_rooms),
        ("Make a booking", make_booking), ("View bookings", view_bookings),
        ("Modify a booking", modify_booking), ("Cancel a booking", cancel_booking),
        ("Check-in / check-out", check_in_out), ("Manage rooms (add / price / remove)", manage_rooms),
        ("Reports & summary", show_report)]               # (label, function to run)

def show_menu():
    print("\n" + "=" * 42 + f"\n   MOOHAMMAD HOTEL - BOOKING MANAGER\n   Today: {TODAY}\n" + "=" * 42)
    for number, (label, action) in enumerate(MENU, start=1):
        print(f"{number:>2}. {label}")
    print(" 0. Exit")

def main():
    print("Welcome to Moohammad Hotel Booking Manager!")
    if ask_yes_no("Load sample data to try the system?"):
        load_sample_data()
    running = True
    while running:                                       # repeat until the user chooses Exit
        show_menu()
        try:
            choice = int(input("Choose an option: ").strip())
        except ValueError:
            print("  ! Please type a number from the menu.")
            continue
        if choice == 0:
            print("\nGoodbye! Thank you for using Moohammad Hotel Booking Manager.")
            running = False
        elif 1 <= choice <= len(MENU):
            MENU[choice - 1][1]()                        # run the function for this menu line
        else:
            print(f"  ! Invalid choice. Please pick a number from 0 to {len(MENU)}.")

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\nProgram ended. Goodbye!")
