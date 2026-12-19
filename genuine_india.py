"""Fictional positive recruitment interactions. No personal contact data."""
import random
import pandas as pd
from india_examples import roles, cities

notes = """The panel can meet at {time} IST. Please reply with your preferred date and the name on your application.
Your first round is on {day}. Carry your college ID for entry and a copy of your resume.
Thanks for speaking with me. I've attached the JD and the salary breakup we discussed. Let me know if the notice period works.
Could you share your updated CV and earliest joining date? The hiring manager is available after lunch on {day}.
Aapka CV mil gaya hai. {day} ko {time} baje Teams interview ke liye available hain?
Kal wali call miss ho gayi thi. Aaj {time} pe baat kar sakte hain kya?
Offer letter portal pe upload ho gaya hai. Joining date change karni ho toh HR ko mail kar dena.
Stipend har mahine ki last working day pe credit hoga. College se NOC joining ke time le aana.
Please confirm by {day} if you plan to attend. We'll release unused slots to students on the waitlist.
For the walk-in on {day}, report to the ground floor reception at {time}. Ask for the HR desk.
The placement cell has the shortlist. Students with a lab exam on {day} may attend the second batch.
We accept a provisional degree certificate if your university hasn't issued the final one.
Your application is on hold pending semester results. Please update your CGPA on the careers portal when available.
Candidates from the 2026 batch can apply with up to one active backlog. All papers must be cleared by joining.
Please check the revised CTC sheet. Employer PF and gratuity are included in the annual figure.
The monthly take-home will depend on PF and tax deductions. Our HR partner can explain the calculation on {day}.
The variable component is paid quarterly. The attached annexure lists the fixed pay separately.
During probation you receive full fixed pay. The appraisal cycle starts in April.
We can move your joining date to the first Monday after your last working day. Please confirm once your release date is final.
We've received your acceptance. Your reporting manager will call at {time} on {day} to plan your first week.
Once you join, add your bank account and IFSC under Payroll in the employee self-service portal.
Please bring your PAN and a cancelled cheque to the HR counter on your first working day for salary processing.
Your UAN can be updated after induction. If this is your first job, the PF team will guide you.
The background check starts after offer acceptance. You'll receive a consent form in your candidate dashboard.
Please upload a masked Aadhaar or another accepted proof of address in the secure onboarding portal after signing.
Do not share bank details over WhatsApp. Payroll enrolment is handled in person after joining.
There is no application fee. Apply directly using the vacancy number on our official careers page.
No deposit is payable for the laptop. IT will record the asset number when you collect it.
Travel reimbursement is available for the final round. Keep the original bus or train ticket and submit it at reception.
The company pays the course fee directly. The first two weeks of training count towards your internship.
Your stipend will be prorated for the first month. Attendance is approved by your mentor every Friday.
The internship runs for six months. A PPO depends on performance and headcount at the end of the term.
Please confirm whether your institute allows a full-time internship during the final semester.
You can work from home on Wednesdays and Fridays. The rest of the team meets at the office on other weekdays.
The shift ends at 10 pm. Office transport is available within city limits. Would this schedule work for you?
The recruiter will share the meeting invite on your registered email. This WhatsApp group is for batch timings only.
Thanks for the referral. Please submit your profile through the employee referral link so we can track it.
The assignment takes about 40 minutes. Use the sample data attached and reply with a PDF by {day}.
Your test submission came through. The next round covers your approach and a short discussion about your project.
Could you share a link to one college project and mention which part you worked on?
Our team reviewed your application. Can we have a quick call at {time} about your preferred work location?
Are you open to relocating? We provide guest house accommodation for the first week.
The selection round will be in English or Hindi. Please indicate your preference when booking a slot.
Your offer expires on {day}. If you need more time to review the terms, reply to this thread.
Thank you for attending the interview. We'll update you by {day} after the panel submits its feedback.
The hiring round has been delayed by a week. Your existing application remains valid.
Please ignore the earlier calendar invite. The revised invite for {day} has the correct meeting link.
Your joining kit will be available at reception. Bring the signed appointment letter and two passport size photographs.""".splitlines()

def generate():
    rng=random.Random(910)
    rows=[]
    for i,note in enumerate(notes):
        for j,(role,task,pay) in enumerate(rng.sample(roles,len(roles))):
            city=rng.choice(cities)
            msg=note.format(time=rng.choice(['10 am','11:30 am','2 pm','4:30 pm']),day=rng.choice(['Monday','Tuesday','Wednesday','Thursday','Friday']))
            options=[
                ('excerpt',msg),
                ('chat',f'Hi, about the {city} {role} opening. {msg}'),
                ('email',f'Subject: {role.title()} - {city}\nDear applicant, we received your CV. You would {task}. Compensation: {pay}. {msg}\nRegards, Talent team'),
                ('chat',f'Hi {rng.choice(["Aman","Neha","Arjun","Riya","Ananya","Adil"])}, following up on the {role} position in {city}. {msg}'),
                ('email',f'Re: {role.title()} | {city} | {pay}\n{msg}\nRegards, Recruitment team'),
                ('call',f'Hello, am I speaking to the applicant for {role}? This is about the {city} team. {msg}')]
            channel,text=options[j%6 if j!=6 else 3]
            rows.append(dict(text=text,group=f'benign-{i:02}',channel=channel,source='synthetic_genuine',fraudulent=0,split='train'))
    return pd.DataFrame(rows)
