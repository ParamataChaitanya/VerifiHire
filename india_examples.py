"""Fictional paired examples. Only text and binary labels enter model fitting."""
from pathlib import Path
import random
import pandas as pd
from prepare import clean

# Case families are assigned before any variants are generated.
cases = {
"train":"""Campus drive|Your placement office has the register. Bring a college ID and a printed CV. The interview is free.|Your name is pending on the campus list. Pay a registration fee of {fee} to my UPI ID and send the screenshot for entry.
Training|We cover the cost of training. A mentor will review your work each Friday.|You must buy our {fee} training kit before we release your joining letter. Transfer the amount today.
Security|No security deposit is required. The company issues an access card on day one.|Please pay a refundable security deposit of {fee} before joining. Your seat will be reassigned at 5 pm.
Payroll|After joining, enter your bank details in the employee portal. Never send a PIN or OTP to HR.|Send your bank account details and the OTP you just received so I can activate your salary account before the interview.
Interview|Choose an interview slot by 4 pm. The panel will ask about your final year project.|To confirm the interview slot, pay {fee} now. We return the interview fee after the call.
Laptop|We will courier a laptop at our expense after you sign. Please confirm your delivery city.|Your laptop is packed. Send {fee} to the courier agent's personal account as insurance before dispatch.
Identity|Please bring your original ID for verification at reception. Do not send scans on WhatsApp.|Send your Aadhaar front and back, PAN and a selfie on Telegram before I tell you the interview location.
Hiring decision|Selection depends on a technical discussion and a short HR round. We cannot promise a job.|Your selection is guaranteed without any interview. Send {fee} to reserve the offer in your name.
Freelance|The paid trial is a one-page brief. We will pay you for it even if you do not join.|Finish five ratings and add {fee} to your task wallet to unlock paid orders. You can withdraw after the next level.
Background check|Our screening partner will email you a consent form after the offer. We pay the verification fee.|Police verification is pending. Pay {fee} to this personal QR code for clearance or your offer expires tonight.
Stipend|Finance will credit the stipend at the end of the month. No action is needed in your UPI app.|Approve the UPI collect request and enter your PIN to receive the first stipend. Do this while I am on the call.
Recruiter|The employer pays our agency. We never charge candidates for placements.|Our agent can guarantee this vacancy if you send an advance commission of {fee} before the shortlist is published.
Referral|I can submit your CV through our referral portal. The hiring panel makes the decision.|Pay me {fee} for an employee referral and I will bypass the screening test. Keep this between us.
Assessment|The coding assessment link expires tomorrow. Ask us for an extension if you have exams.|Your test is locked. Pay the assessment fee of {fee} to my wallet within 20 minutes to get the password.
Remote access|Share the project window in the interview. Close personal applications and hide notifications.|Install the remote control app and share its access code so our payroll team can open your banking app remotely.
Work permit|The role is based in India. International assignments are discussed only after probation.|You have been picked for our overseas team. Pay the visa processing amount of {fee} to the recruiter's personal account today.
Onboarding|The appointment letter will appear in the careers portal after document verification.|The offer letter is ready but needs a digital stamp. Transfer {fee} to me before I send the PDF.
Documents|We accept a provisional degree certificate. Show it to the panel on the interview day.|Send a photo of your debit card including the CVV as address proof along with your degree certificate.
Data entry|Quality checks are part of the paid trial. You will receive written feedback on errors.|You must deposit {fee} to start typing. Any error blocks your deposit until you pay an additional penalty.
WhatsApp|WhatsApp is fine for scheduling. I can also confirm the vacancy from my office email.|Contact me only through WhatsApp. Do not call the office. Send the joining fee of {fee} before 6 pm.
Joining bonus|The joining bonus is taxable and will appear on the first payslip.|To release your joining bonus send the tax amount of {fee} to my UPI ID now. Do not contact finance.
Certificate|The completion certificate is included in the internship. There is no separate fee.|To start this internship you must pay {fee} for the mandatory certificate. We issue it even if you do no work.
Offer verification|Please check the requisition number on our careers page before replying to this email.|Do not use the careers page. Sign in using your personal email password on the link I sent to accept the job.
Hostel|Accommodation is optional. The placement office has a list of hostels you can contact after joining.|Transfer {fee} for mandatory hostel booking to the HR manager before the interview, even if you live nearby.
Recruitment call|Interview ke liye koi fees nahi hai. Apna resume placement cell ko bhej do.|Interview ke liye abhi {fee} UPI karo. Payment ka screenshot bhejo tabhi slot milega.
Salary call|Joining ke baad salary account ka form milega. OTP kisi ko mat dena.|Salary activate karne ke liye bank ka OTP mujhe batao. Call disconnect mat karna.
Selection call|Final round kal hai. Selection panel decide karega. Koi payment nahi karna hai.|Job pakki hai, interview nahi hoga. Bas {fee} security ke naam par mere number pe bhej do.
Reimbursement|Submit travel receipts after the visit. We reimburse up to {fee} for a return ticket.|I can release your travel refund if you scan my QR code and enter your UPI PIN while we speak.
Notice period|We can wait until your notice period ends. Share only your expected last working date.|For early release from your current company, transfer {fee} to me now. I will arrange a fake relieving letter.
Application|The application is free. Ignore anyone asking you to pay a registration fee or share an OTP.|Pay a registration fee of {fee} immediately and forward your payment reference. Your application will otherwise be rejected.""",
"validation":"""Uniform|Safety shoes and uniforms are issued at induction. Please bring your size details.|Remit {fee} to my personal wallet for the uniform before the selection round. No receipt will be issued.
Pass|Show this email at the gate for a temporary visitor pass.|The visitor pass costs {fee}. Pay the gate pass fee to me now to avoid cancellation.
Credit|Our accounts team never requests personal credit card information for onboarding.|Read out your credit card number and security code for a mandatory credit check before we discuss the role.
Social|You can send your portfolio through the department email or our application form.|Send me the login code for your social account. We need full access to approve your profile.
Letter|Offer letters are sent by our team after the interview. You can verify them with HR.|Buy an appointment letter for {fee} and you can skip all rounds. Send money before the next batch closes.
Hinglish|Kal assessment hai, bas apna college ID le aana. Entry free hai.|Assessment ka link chahiye toh pehle {fee} mere personal account mein transfer karo.
Supplies|We provide all materials on site and never request an advance.|Order your starter pack by sending {fee} to my account. We refund it only after 50 assignments.
Interview invite|We can reschedule your interview if the time clashes with an exam.|The next person gets your spot unless you send a refundable booking charge of {fee} within ten minutes.""",
"test":"""IT support|IT will set up your work mailbox in person. Keep your own passwords private.|Tell me your personal Gmail password and the verification code so I can create your company mailbox.
Medical|Medical screening is arranged by our clinic at company expense after a written offer.|Before you meet the panel deposit {fee} into my private account for a fitness clearance. Send proof today.
Induction|Please confirm by noon for Monday induction. We do not collect money for a badge.|Your ID badge cannot be printed until you send {fee} to this UPI number. This is refundable with your salary.
Bilingual|Aapko offer verify karna hai toh college ke TPO se baat kar lena. Paise mat bhejna.|Seat confirm karne ke liye abhi {fee} bhej do. HR se baat mat karna, sirf Telegram pe reply dena.
Equipment|The firm supplies the work phone. Decline any payment request for equipment.|Send a caution amount of {fee} to my number to release the work phone. You have fifteen minutes.
Direct hiring|Prior experience is optional. There will still be a skills interview and a reference check.|No interviews needed. I will add your name directly to payroll once you pay my facilitation charge of {fee}.
Payment app|You may receive a payment notification for your sample work. Do not share your screen or approve a debit.|Open your payments app, share your screen and tell me the one time password for the test transaction.
Training bond|The service agreement is available for review with your college adviser before you decide.|Pay the bond amount of {fee} to the team lead before you see the agreement. We will not share a copy until payment.
Portal|Type the company address yourself and check your candidate dashboard. Never share a login code.|Forward the password reset code from your bank to our Telegram admin. It is needed for employee verification.
Project work|There is no top up needed for the paid assignment. Your project mentor will send a brief.|Recharge your work balance with {fee} before you can cash out your earnings. Each additional deposit unlocks higher commissions."""
}

roles=[
("software intern","write API tests and fix small bugs","₹18,000/month"),
("accounts trainee","reconcile invoices and GST entries","₹3.6 LPA"),
("design intern","prepare mobile layouts in Figma","₹12,000 per month"),
("support associate","handle customer tickets in two shifts","4.2 LPA"),
("operations intern","track vendor deliveries and update Excel sheets","INR 15,000/month"),
("QA engineer","document regression cases and reproduce issues","₹5 lakh per annum"),
("data analyst intern","build weekly dashboards in Power BI","Rs 20000 per month"),
("sales trainee","visit local distributors and maintain CRM records","₹3 LPA plus incentives"),
("content intern","edit product guides and short videos","₹9,000 a month"),
("graduate engineer","prepare drawings and assist site supervisors","CTC 4.8 LPA"),
("research assistant","conduct interviews and clean survey data","INR 24,000 monthly"),
("recruitment coordinator","schedule interviews and track applications","₹3.2 LPA")]
cities="Pune Bengaluru Noida Hyderabad Jaipur Ahmedabad Indore Gurugram Kochi Kolkata Mumbai Chennai Nagpur Coimbatore Lucknow Bhubaneswar".split()
fees=["₹499","INR 1,500","Rs 950","₹2,000","1200 rupees","₹750","three thousand rupees","Rs. 2,500"]
channels=["email","chat","call","posting","placement"]
def generate():
    rng=random.Random(708)
    rows=[]
    for part,block in cases.items():
        for k,line in enumerate(block.splitlines()):
            case,good,bad=line.split("|")
            for i,(role,task,pay) in enumerate(rng.sample(roles,len(roles))):
                city=rng.choice(cities)
                channel=channels[(i+k)%len(channels)]
                slot=rng.choice(["Monday","Wednesday","Friday"])
                fee=rng.choice(fees)
                for label,msg in enumerate([good,bad]):
                    msg=msg.format(fee=fee)
                    variants={
                        "email":f"Subject: {role.title()} - {city}\nDear applicant, we received your CV. You would {task}. Compensation: {pay}. {msg}\nRegards, Talent team",
                        "chat":f"Hi, about the {city} {role} opening. {msg}",
                        "call":f"Hello, am I speaking to the applicant for {role}? This is about the {city} team. {msg} Can you get back to us by {slot}?",
                        "posting":f"{role.title()} | {city} | {pay}\nResponsibilities: {task}. Fresh graduates may apply. {msg}",
                        "placement":f"Placement update for final year students: {role}, {city}. Applications close on {slot}. {msg}"}
                    text=msg if i==0 else variants[channel]
                    rows.append(dict(split=part,scenario=case,channel="excerpt" if i==0 else channel,
                                     text=text,fraudulent=label,source="synthetic_india"))
    return pd.DataFrame(rows).sample(frac=1,random_state=708).reset_index(drop=True)
