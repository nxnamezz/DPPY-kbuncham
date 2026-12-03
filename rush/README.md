Hotel Booking Manager

Purpose
A console app for hotel front-desk staff to manage room reservations. It replaces paper records and prevents double bookings.

Main Features
Rooms: view, sort and search by dates, number of guests and maximum price
Bookings: create a booking with an automatic total price
Change or cancel: modify dates, guests or phone. Cancelling is free 2+ days before check-in, otherwise one night is charged
Check-in / check-out: extra nights are charged if a guest stays past the planned date
Room management: add rooms, change prices, remove rooms
Reports: revenue, average stay, most booked room, tonight's occupancy, arrivals in the next 7 days
Validation: no overlapping bookings, no past dates, room capacity checks, and invalid input never crashes the program

How it runs
The user picks a number, and an if / elif / else chain calls the matching function.
When the function finishes, the menu appears again.
The loop stops only when the user chooses 0 (Exit)..
