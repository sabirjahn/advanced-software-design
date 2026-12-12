# Decision 001: one app with three modules

- Problem: a small team has to build booking, saving and email, and must be able to explain who decides the last ticket.
- Choice: begin with one app containing Booking, Storage and Notification modules.
- Reason (benefit): a small team runs and releases one application, while each job stays in its own module.
- Cost: the modules are released together; a change to the email ships with the whole application.
- Alternative examined later: separate services could allow independent releases, but add network communication, recovery and operating work.
- Reconsider when: another team needs to change the email without releasing booking.
