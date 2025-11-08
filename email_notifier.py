def send_summary_mail(receiver_email, analytics):
    import os
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from dotenv import load_dotenv

    # Load environment variables from .env file
    load_dotenv()

    sender = os.getenv("EMAIL_USER")
    app_password = os.getenv("EMAIL_PASS")

    if not sender or not app_password:
        raise ValueError("❌ Missing EMAIL_USER or EMAIL_PASS in .env file")

    # Create the email message
    message = MIMEMultipart("alternative")
    message["Subject"] = "📊 File Organizer Summary Report"
    message["From"] = sender
    message["To"] = receiver_email

    # Extract analytics data safely
    total_files = analytics.get("total_files", 0)
    total_size_mb = analytics.get("total_size_bytes", 0) / (1024 * 1024)
    time_taken = analytics.get("time_taken_sec", 0)
    categories = analytics.get("categories", {})

    # Build the email body
    categories_text = "\n".join(f"- {k}: {v}" for k, v in categories.items()) or "None"

    body = f"""
    ✅ File Organization Summary

    📂 Total Files Organized: {total_files}
    💾 Total Size: {total_size_mb:.2f} MB
    ⏱ Time Taken: {time_taken:.2f} sec
    🗂 Categories:
    {categories_text}
    """

    # Attach the text body
    message.attach(MIMEText(body, "plain"))

    # Send email using Gmail's secure SMTP server
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, app_password)
            server.send_message(message)
        print("✅ Email sent successfully!")
    except smtplib.SMTPAuthenticationError:
        print("❌ Authentication failed — check Gmail App Password.")
    except Exception as e:
        print(f"⚠️ Email sending failed: {e}")
