"""Seed demo data (idempotent — safe to run more than once).

Creates demo users, 8 services, 6 knowledge articles, sample tickets,
appointments, payments and notifications.

Demo logins (passwords in the seed output and START_HERE.md):
  admin@nextstep.tech / Admin123!   (admin)
  tech@nextstep.tech  / Tech123!    (technician)
  user@nextstep.tech  / User123!    (user)
"""
from datetime import date, timedelta

from django.utils import timezone

from django.core.management.base import BaseCommand
from django.db import transaction

from appointments.models import Appointment
from chat.models import ChatMessage, ChatRoom
from knowledgebase.models import KnowledgeArticle
from notifications.utils import notify
from payments.models import Payment
from services.models import Proposal, Service, ServiceRequest
from core.models import Review
from notifications.models import Notification
from tickets.models import InternalNote, Ticket, TicketComment, TicketRating
from users.models import User
from network.models import ProfessionalProfile, Connection, Endorsement, Recommendation, Job, Post

SERVICES = [
    ("Network Setup & Support", "Complete home and office network setup, "
     "Wi-Fi optimisation and troubleshooting.", "1.00", "Network"),
    ("Cloud Migration", "Move your systems to the cloud safely — planning, "
     "migration and post-migration support.", "1.00", "Cloud"),
    ("Cybersecurity Audit", "Full security audit: vulnerability scan, "
     "firewall review and a written fix plan.", "1.00", "Security"),
    ("IT Consulting", "Expert advice on systems, software and digital "
     "strategy for your business.", "1.00", "IT Consulting"),
    ("Managed IT Support", "Monthly support plan: monitoring, updates and "
     "priority helpdesk for your team.", "1.00", "Support"),
    ("Data Backup & Recovery", "Automated backups and fast recovery so you "
     "never lose business data.", "1.00", "Cloud"),
    ("Website Development", "Modern, fast business websites built and "
     "hosted for you.", "1.00", "IT Consulting"),
    ("Hardware Repair", "Diagnosis and repair of laptops, desktops and "
     "office hardware.", "1.00", "Support"),
]

ARTICLES = [
    ("How to reset your password", "Go to the login page and click "
     "'Forgot password' and follow the reset link. "
     "Always use a password of at least 8 characters with a mix of letters "
     "and numbers.", "Account"),
    ("WiFi is slow — what to check first", "Restart your router, move closer "
     "to the access point, and check how many devices are connected. If the "
     "problem continues, open a support ticket and our network team will help.",
     "Network"),
    ("How to book an appointment", "Open Appointments, pick a consultant, a "
     "date and a free time slot, then confirm. You will get an in-app "
     "notification when staff confirm it.", "Booking"),
    ("How payments work", "Payment is by manual NayaPay transfer: send the "
     "amount to the account shown at checkout, submit your transaction ID, "
     "and an admin verifies it before the payment is marked completed. "
     "Every service is currently Rs 1.", "Billing"),
    ("Keeping your business safe from phishing", "Never click links in "
     "unexpected emails. Check the sender address, and report suspicious "
     "messages to our security team through a ticket.", "Security"),
    ("What happens after I open a ticket?", "Our system classifies your "
     "ticket automatically, an admin assigns it to a technician, and you can "
     "follow progress and chat with support from the ticket page.", "Support"),
]


class Command(BaseCommand):
    help = "Seed the database with demo users, services, articles and samples."

    @transaction.atomic
    def handle(self, *args, **options):
        users = {}
        for email, name, username, pwd, role in [
            ("admin@nextstep.tech", "Admin User", "admin", "Admin123!", "admin"),
            ("tech@nextstep.tech", "Bilal Ahmed", "tech", "Tech123!", "technician"),
            ("user@nextstep.tech", "Demo Client", "client", "User123!", "user"),
        ]:
            user, created = User.objects.get_or_create(
                email=email, defaults={"name": name, "username": username,
                                       "role": role})
            if created:
                user.set_password(pwd)
                user.save()
            users[email] = user
            self.stdout.write(f"user: {email} ({'created' if created else 'exists'})")

        services = {}
        for title, desc, price, category in SERVICES:
            svc, _ = Service.objects.update_or_create(
                title=title, defaults={"description": desc, "price": price,
                                       "category": category})
            services[title] = svc

        # v5: rename the old demo-payments article in existing databases.
        KnowledgeArticle.objects.filter(title="How demo payments work").update(
            title="How payments work")
        for title, body, category in ARTICLES:
            KnowledgeArticle.objects.update_or_create(
                title=title, defaults={"body": body, "category": category,
                                       "tags": category.lower()})

        client = users["user@nextstep.tech"]
        tech = users["tech@nextstep.tech"]
        svc = services["Managed IT Support"]

        ticket, created = Ticket.objects.get_or_create(
            user=client, title="Office Wi-Fi keeps dropping",
            defaults={"description": "The Wi-Fi in our office drops every "
                      "hour. The router restarts do not help.",
                      "service": svc, "priority": "high",
                      "assigned_to": tech, "status": "in_progress"})
        if created:
            notify(client, f"Ticket #{ticket.pk} created.", "ticket", email=False, link=f"/tickets/{ticket.pk}")

        Ticket.objects.get_or_create(
            user=client, title="Need advice on moving to the cloud",
            defaults={"description": "We want to migrate our file server to "
                      "the cloud. Please advise on the best plan.",
                      "service": services["Cloud Migration"], "priority": "low"})

        appt_date = date.today() + timedelta(days=2)
        Appointment.objects.get_or_create(
            user=client, consultant="Ahmed Raza", date=appt_date,
            time_slot="10:00",
            defaults={"service": services["IT Consulting"],
                      "notes": "Discuss cloud migration plan.",
                      "status": "confirmed"})

        Payment.objects.get_or_create(
            user=client, service=svc, amount="1.00",
            defaults={"method": "nayapay_manual", "status": "completed", "transaction_id": "SEED-NP-001"})

        # Marketplace demo data (v2): open requests + a pending proposal.
        req1, _ = ServiceRequest.objects.get_or_create(
            user=client, service=services["Network Setup & Support"],
            description="Set up Wi-Fi for our new 10-person office.",
            defaults={"priority": "high", "status": "pending"})
        ServiceRequest.objects.get_or_create(
            user=client, service=services["Website Development"],
            description="Build a 5-page business website with a contact form.",
            defaults={"priority": "medium", "status": "pending"})
        Proposal.objects.get_or_create(
            service_request=req1, technician=tech,
            defaults={"price": "1.00", "estimated_days": 2,
                      "message": "I can survey the office and install access points within 2 days.",
                      "status": "pending"})

        ChatRoom.objects.get_or_create(
            user=client, ticket__isnull=True,
            defaults={"title": "General Support"})

        # ---- v2.1 richer demo data (idempotent, [Demo]-prefixed) ----
        # Extra demo people so marketplace/reviews look alive. Main demo
        # logins above are unchanged.
        extra_users = {}
        for email, name, username, pwd, role in [
            ("client2@nextstep.tech", "Ayesha Khan", "client2", "User123!", "user"),
            ("tech2@nextstep.tech", "Sara Malik", "tech2", "Tech123!", "technician"),
        ]:
            u, created = User.objects.get_or_create(
                email=email, defaults={"name": name, "username": username, "role": role})
            if created:
                u.set_password(pwd); u.save()
            extra_users[email] = u
        client2 = extra_users["client2@nextstep.tech"]
        tech2 = extra_users["tech2@nextstep.tech"]
        now = timezone.now()

        # Tickets across every Kanban column / priority / category.
        # (owner, title, description, service, priority, status, assignee,
        #  sla_due_in_hours, created_days_ago)
        demo_tickets = [
            (client, "[Demo] VPN will not connect from home",
             "The VPN client times out when connecting from home internet.",
             "Network Setup & Support", "high", "open", None, 5, 0),
            (client, "[Demo] Suspicious phishing email received",
             "Staff received a phishing email asking for passwords. Urgent check.",
             "Cybersecurity Audit", "critical", "in_progress", tech, 3, 0),
            (client2, "[Demo] Cloud backup failing every night",
             "The cloud backup job fails with a storage error since Monday.",
             "Data Backup & Recovery", "medium", "open", None, 20, 1),
            (client2, "[Demo] Laptop screen flickers",
             "Laptop display flickers after waking from sleep.",
             "Hardware Repair", "low", "in_progress", tech2, 60, 2),
            (client, "[Demo] Password reset for new starter",
             "New starter cannot login; password reset link never arrives.",
             "Managed IT Support", "medium", "resolved", tech, -30, 3),
            (client2, "[Demo] Website contact form not sending",
             "Contact form submissions never reach our inbox.",
             "Website Development", "high", "resolved", tech2, -50, 4),
            (client, "[Demo] Advice on upgrading office network",
             "We need consulting advice to upgrade switches and Wi-Fi.",
             "IT Consulting", "low", "closed", tech, -120, 7),
            (client2, "[Demo] Email server outage this morning",
             "Email is down for the whole office since 8am.",
             "Managed IT Support", "critical", "open", None, -2, 0),
        ]
        seeded_tickets = {}
        for owner, title, desc, svc_title, prio, status_, assignee, sla_h, days in demo_tickets:
            t, created = Ticket.objects.get_or_create(
                user=owner, title=title,
                defaults={"description": desc, "service": services[svc_title],
                          "priority": prio, "status": status_,
                          "assigned_to": assignee})
            if created:
                # Backdate + set SLA only on first creation; reruns never
                # overwrite a ticket Qadir has since edited.
                Ticket.objects.filter(pk=t.pk).update(
                    created_at=now - timedelta(days=days),
                    sla_due_at=now + timedelta(hours=sla_h),
                    resolved_at=(now - timedelta(days=max(days - 1, 0))
                                 if status_ in ("resolved", "closed") else None))
                t.refresh_from_db()
            seeded_tickets[title] = t

        TicketComment.objects.get_or_create(
            ticket=seeded_tickets["[Demo] VPN will not connect from home"],
            author=client,
            defaults={"body": "It worked last week; nothing changed at home."})
        TicketComment.objects.get_or_create(
            ticket=seeded_tickets["[Demo] Suspicious phishing email received"],
            author=tech,
            defaults={"body": "Do not click the link. I am checking mail logs now."})

        # Service requests + proposals in varied states.
        req_specs = [
            (client2, "Cybersecurity Audit",
             "[Demo] Security audit for our 15-person office before ISO review.",
             "high", "pending"),
            (client, "Cloud Migration",
             "[Demo] Migrate our file server and email to the cloud.",
             "medium", "in_progress"),
            (client2, "Hardware Repair",
             "[Demo] Repair two office laptops with broken hinges.",
             "low", "completed"),
        ]
        demo_reqs = {}
        for owner, svc_title, desc, prio, status_ in req_specs:
            r, _ = ServiceRequest.objects.get_or_create(
                user=owner, service=services[svc_title], description=desc,
                defaults={"priority": prio, "status": status_})
            demo_reqs[desc] = r
        Proposal.objects.get_or_create(
            service_request=demo_reqs[req_specs[0][2]], technician=tech2,
            defaults={"price": "1.00", "estimated_days": 3,
                      "message": "Full audit with written fix plan in 3 days.",
                      "status": "pending"})
        Proposal.objects.get_or_create(
            service_request=demo_reqs[req_specs[1][2]], technician=tech,
            defaults={"price": "1.00", "estimated_days": 5,
                      "message": "Phased migration with zero downtime window.",
                      "status": "accepted"})
        Proposal.objects.get_or_create(
            service_request=demo_reqs[req_specs[1][2]], technician=tech2,
            defaults={"price": "1.00", "estimated_days": 7,
                      "message": "Migration plus staff training included.",
                      "status": "rejected"})

        # Payments in varied states (manual NayaPay records).
        for owner, svc_title, amount, status_ in [
            (client, "Network Setup & Support", "1.00", "completed"),
            (client2, "Cybersecurity Audit", "1.00", "completed"),
            (client, "IT Consulting", "1.00", "pending"),
            (client2, "Hardware Repair", "1.00", "refunded"),
        ]:
            Payment.objects.get_or_create(
                user=owner, service=services[svc_title], amount=amount,
                status=status_,
                defaults={"method": "nayapay_manual",
                          "transaction_id": f"SEED-NP-{svc_title[:4].upper()}-{status_}"})

        # Appointments: future, varied consultants/statuses.
        for owner, consultant, svc_title, days, slot, status_, notes in [
            (client2, "Ayesha Khan", "Cybersecurity Audit", 1, "11:00",
             "pending", "[Demo] Discuss audit scope."),
            (client, "Bilal Ahmed", "Network Setup & Support", 3, "14:00",
             "confirmed", "[Demo] Office Wi-Fi survey."),
            (client2, "Sara Malik", "Cloud Migration", 5, "09:00",
             "confirmed", "[Demo] Cloud migration kickoff."),
        ]:
            Appointment.objects.get_or_create(
                user=owner, consultant=consultant,
                date=date.today() + timedelta(days=days), time_slot=slot,
                defaults={"service": services[svc_title], "status": status_,
                          "notes": notes})

        # Reviews (unique per user+service).
        for owner, svc_title, rating, comment in [
            (client, "Managed IT Support", 5, "Fast, friendly support every time."),
            (client2, "Network Setup & Support", 4, "Office Wi-Fi is solid now."),
            (client, "Cloud Migration", 5, "Migration finished ahead of schedule."),
        ]:
            Review.objects.get_or_create(
                user=owner, service=services[svc_title],
                defaults={"rating": rating, "comment": comment})

        # Chat room with a short seeded conversation.
        room, _ = ChatRoom.objects.get_or_create(
            user=client, title="[Demo] VPN help",
            defaults={"ticket": seeded_tickets["[Demo] VPN will not connect from home"]})
        for sender, text in [
            (client, "Hi, my VPN will not connect from home."),
            (tech, "Hi! Please restart the router and try again, then tell me the error."),
            (client, "Still timing out after restart."),
        ]:
            ChatMessage.objects.get_or_create(room=room, sender=sender, message=text)

        # Notifications (stable messages => idempotent).
        for owner, message, type_, is_read in [
            (client, "[Demo] Your appointment with Bilal Ahmed is confirmed.",
             "appointment", False),
            (client, "[Demo] NayaPay payment of Rs 1 verified.", "payment", True),
            (tech, "[Demo] A critical phishing ticket was assigned to you.",
             "ticket", False),
        ]:
            Notification.objects.get_or_create(
                user=owner, message=message, type=type_,
                defaults={"is_read": is_read})

        # ---- v3 examples: rating + staff-only internal note (demo) ----
        resolved_demo = seeded_tickets["[Demo] Password reset for new starter"]
        TicketRating.objects.get_or_create(
            ticket=resolved_demo,
            defaults={"user": client, "score": 5,
                      "comment": "[Demo] Resolved quickly, thank you."})
        InternalNote.objects.get_or_create(
            ticket=seeded_tickets["[Demo] Suspicious phishing email received"],
            author=tech,
            defaults={"body": "[Demo] Internal: check mail gateway logs; "
                              "do not share raw headers with customer."})
        for u, phone in [(client, "+92 300 0000001"), (tech, "+92 300 0000002")]:
            if not u.phone:
                u.phone = phone
                u.save(update_fields=["phone"])


        # v36 LinkedIn-style demo data: profiles, posts, internships + jobs
        admin = users["admin@nextstep.tech"]
        for u, headline, skills, loc, exp in [
            (tech, "IT Support Technician | Networking & Windows", "Networking, Windows, Hardware", "Bahawalpur", "Helping offices stay connected — Wi-Fi, VPN and hardware support."),
            (tech2, "Cloud & Web Technician | Django, React", "Django, React, Cloud, PostgreSQL", "Bahawalpur", "Building fast web apps and migrating teams to the cloud."),
            (client, "Business Owner | Next Step Tech client", "Management, Cloud", "Bahawalpur", "Running a growing business on reliable IT support."),
            (client2, "Operations Manager", "Operations, Security, Backup", "Pakistan", "Focused on secure, backed-up, always-on operations."),
            (admin, "Platform Administrator | Next Step Tech", "Django, React, PostgreSQL", "Pakistan", "Building the Next Step Tech services + professional network platform."),
        ]:
            ProfessionalProfile.objects.update_or_create(user=u, defaults={"headline": headline, "skills": skills, "location": loc, "experience": exp})
        for a,b in [(client,tech),(client,admin),(client2,tech2),(tech,tech2),(client2,tech)]:
            Connection.objects.get_or_create(from_user=a, to_user=b, defaults={"status": "accepted"})
        for endorser, endorsed, skill in [(client,tech,"Networking"),(client2,tech2,"Cloud"),(tech,tech2,"Django"),(admin,tech,"Windows")]:
            Endorsement.objects.get_or_create(endorser=endorser, endorsed=endorsed, skill=skill)
        for author, subject, text in [
            (client, tech, "Bilal solved our network issue quickly and professionally."),
            (client2, tech2, "Sara migrated our backups to the cloud with zero downtime. Highly recommended."),
        ]:
            Recommendation.objects.get_or_create(author=author, subject=subject, text=text)
        job_ages_hours = [26, 50, 74, 5, 49, 122]  # varied, not all "just now"
        for (title, company, loc, jtype, desc, skills), age_h in zip([
            ("IT Support Intern", "Next Step Tech", "Bahawalpur", "Internship", "Help users, learn ticketing, networking and Windows support with our technicians.", "Windows, Networking, Communication"),
            ("Web Development Intern", "Next Step Tech", "Remote", "Internship", "Build React and Django features, learn Git, APIs and deployment.", "React, Django, Git"),
            ("Cybersecurity Intern", "Next Step Tech", "Bahawalpur", "Internship", "Assist with security audits, phishing awareness and firewall checks.", "Security, Networking, Linux"),
            ("Junior Web Developer", "Next Step Tech", "Remote", "Full-time", "Build React and Django features for our services platform.", "React, Django, PostgreSQL"),
            ("Network Technician", "Next Step Tech", "Bahawalpur", "Full-time", "Install and support office Wi-Fi, routers, VPN and structured cabling.", "Networking, Wi-Fi, VPN"),
            ("Help Desk Support Officer", "Next Step Tech", "Pakistan", "Full-time", "First-line support by chat and ticket, SLA tracking and user training.", "Support, Windows, Communication"),
        ], job_ages_hours):
            job, _ = Job.objects.update_or_create(title=title, company=company, defaults={"posted_by": admin, "location": loc, "job_type": jtype, "description": desc, "skills": skills, "is_open": True})
            Job.objects.filter(pk=job.pk).update(created_at=timezone.now() - timedelta(hours=age_h))
        # (author, text, media_type, media_data, age_hours) — varied past times
        demo_posts = [
            (admin, "Welcome to Next Step Tech Community! Connect with technicians, share IT tips, find internships and jobs — all in one place. #NextStepTech #ITSupport #Community", "", "", 145),
            (tech, "Tip: restart your router and check cable connections before opening a Wi-Fi ticket — it fixes many slow network cases. Still stuck? Open a ticket and we will help. #Networking #WiFi #TechTip", "", "", 97),
            (tech2, "We migrated a client to cloud backup this week — automated nightly backups, tested restore, zero downtime. Is your business data protected? #Cloud #Backup #Django", "", "", 49),
            (client, "Great experience with Next Step Tech — our office Wi-Fi issue was solved the same day and the technician explained everything clearly. Highly recommended! #CustomerSuccess #ITSupport", "", "", 26),
            (client2, "Hiring alert: internships are open in IT Support, Web Development and Cybersecurity. Students, apply from the Jobs page and connect with our team! #Internship #Jobs #Bahawalpur", "", "", 5),
            (admin, "New on the platform: professional profiles, connections, endorsements, community posts with photo/video, and direct chat. Update your profile and start connecting! #LinkedInStyle #ProfessionalNetwork", "", "", 2),
        ]
        for author, text, mtype, mdata, age_h in demo_posts:
            post, _ = Post.objects.update_or_create(author=author, text=text, defaults={"media_type": mtype, "media_data": mdata, "location": "Bahawalpur"})
            # created_at is auto_now_add; queryset update backdates demo posts
            Post.objects.filter(pk=post.pk).update(created_at=timezone.now() - timedelta(hours=age_h))
        self.stdout.write(
            f"demo data: {Ticket.objects.count()} tickets, "
            f"{ServiceRequest.objects.count()} service requests, "
            f"{Proposal.objects.count()} proposals, "
            f"{Payment.objects.count()} payments, "
            f"{Appointment.objects.count()} appointments, "
            f"{Review.objects.count()} reviews")

        self.stdout.write(self.style.SUCCESS(
            "Seed complete. Demo logins: admin@nextstep.tech / Admin123!, "
            "tech@nextstep.tech / Tech123!, user@nextstep.tech / User123!"))
