import smtplib

# --- I have put your password here ---
PASSWORD = "kwmc llky zrag fbly"

# --- Possible Emails (Based on your logs) ---
possible_emails = [
    "nfs69679S@gmail.com",  # Double 'h'
    "santhoshh1501@gmail.com",  # Found in your logs
    
        # Found in your logs
]

print(f"Testing Password: {PASSWORD}")
print("------------------------------------------------")

success_email = None

for email in possible_emails:
    print(f"Trying: {email} ... ", end="")
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(email, PASSWORD)
        print(" SUCCESS!")
        success_email = email
        server.quit()
        break # We found it!
    except smtplib.SMTPAuthenticationError:
        print(" Failed")
    except Exception as e:
        print(f" Error: {e}")

print("------------------------------------------------")
if success_email:
    print(f"\n FOUND IT! Your correct Sender Email is: {success_email}")
    print(f"1. Go to Swagger UI.")
    print(f"2. Sender Email: {success_email}")
    print(f"3. Sender Password: {PASSWORD}")
else:
    print("\n NONE WORKED.")
    print("This means the password '' does not belong to ANY of these emails.")
    print("Please generate a NEW password while logged into the correct account.")