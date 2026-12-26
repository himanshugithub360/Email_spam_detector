"""Generate `modern_messages.csv`: modern, email-style and multilingual examples.

The SMS Spam Collection (2012) has no parcel-fee texts, KYC scams, task-job scams,
crypto scams, tech-support scams, long emails, or non-English messages. This script
fills those gaps with hand-written templates, each expanded with different names,
amounts, links and numbers.

Every row keeps its template id in the `group` column, so train.py can keep all
variants of one template on the same side of the train/test split (no leakage).

    python data/make_modern_dataset.py
"""

from __future__ import annotations

import csv
import hashlib
import random
from pathlib import Path

OUT = Path(__file__).with_name("modern_messages.csv")
VARIANTS = 6

SLOTS = {
    "amount": ["₹5,000", "Rs. 9,999", "$500", "£250", "€1,000", "$1,250", "₹25,000", "Rs 1,999", "$89.99", "£1,500"],
    "amt_small": ["250", "1,200", "499", "3,000", "75", "640"],
    "phone": ["+91 98765 43210", "+44 7700 900123", "+1 (415) 555-0147", "08001234567", "+91 70421 88234",
              "+1 202-555-0198"],
    "code": ["482913", "730215", "119384", "905127", "664820", "238471"],
    "day": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "12 March", "the 21st"],
    "time": ["10:30", "4 pm", "9:15 am", "7", "11", "6:45 pm"],
    "name": ["Rahul", "Sarah", "Priya", "James", "Ananya", "Michael", "Fatima", "David"],
    "brand_bank": ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Chase", "Barclays", "HSBC", "Wells Fargo"],
    "courier": ["DHL", "FedEx", "USPS", "India Post", "Royal Mail", "UPS", "Evri"],
    "service": ["Netflix", "Amazon Prime", "Spotify", "Apple", "Microsoft", "PayPal", "Disney+"],
    "hours": ["12", "24", "48", "2"],
    "last4": ["4821", "0937", "1150", "7764"],
    "url_bad": [
        "http://bit.ly/3xK9pQ", "https://sbi-kyc-update.xyz/login", "http://amaz0n-refund.top/claim",
        "https://secure-paypal.com.account-verify.icu/signin", "http://dhl-redelivery.click/track",
        "https://netflix-billing-update.online", "http://185.244.12.7/verify", "https://tinyurl.com/claim-prize",
        "http://appleid.apple.com.verify-id.cam", "https://usps-parcel-fee.buzz/pay", "https://rewards-winner.site/claim",
        "https://indiapost-delivery.shop/pay", "http://hdfc-netbanking.support/kyc", "https://t.me/earn_daily_cash",
        "http://cutt.ly/w3Zt9", "https://microsoft-security-alert.help/fix", "https://rb.gy/7k2ms",
    ],
    "url_official": [
        "https://www.amazon.in/gp/your-account/order-history", "https://www.dhl.com/in-en/home/tracking.html",
        "https://www.netflix.com/account", "https://www.paypal.com/myaccount/activity",
        "https://myaccount.google.com/notifications", "https://www.fedex.com/en-us/tracking.html",
        "https://tools.usps.com/go/TrackConfirmAction", "https://www.flipkart.com/account/orders",
    ],
    "url_track": [
        "https://www.dhl.com/in-en/home/tracking.html", "https://www.fedex.com/en-us/tracking.html",
        "https://tools.usps.com/go/TrackConfirmAction", "https://www.royalmail.com/track-your-item",
        "https://www.ups.com/track", "https://www.indiapost.gov.in/track",
    ],
    "url_good": [
        "https://github.com/team/webapp/pull/42", "https://docs.google.com/document/d/1aBcD", "https://zoom.us/j/88233110",
        "https://calendar.google.com/calendar/event?eid=abc", "https://www.linkedin.com/feed/update/7123",
        "https://www.youtube.com/watch?v=Xk2pQ7", "https://en.wikipedia.org/wiki/Phishing",
        "https://www.bbcgoodfood.com/recipes/easy-pancakes", "https://meet.google.com/abc-defg-hij",
    ],
}

SPAM = [
    # ---------------------------------------------------------------- delivery
    "{courier}: Your parcel is on hold due to an unpaid customs fee of {amount}. Pay now to avoid return: {url_bad}",
    "We tried to deliver your package today but no one was home. Reschedule your delivery here: {url_bad}",
    "{courier} notice: incomplete address information. Update within {hours} hours or your parcel will be returned "
    "{url_bad}",
    "Your shipment is waiting at our warehouse. A small redelivery charge of {amount} is required: {url_bad}",
    # ---------------------------------------------------------------- bank / KYC
    "Dear customer, your {brand_bank} account will be blocked today. Please update your KYC immediately: {url_bad}",
    "{brand_bank} ALERT: Your debit card has been deactivated. Call {phone} to reactivate and share the OTP you "
    "receive.",
    "Your PAN card is not linked. Your {brand_bank} net banking will be suspended. Update now {url_bad}",
    "Unusual sign-in detected on your {brand_bank} account. If this wasn't you, verify your identity: {url_bad}",
    "Hi, I'm calling from {brand_bank} customer care. A refund of {amount} is pending. Please share the OTP you just "
    "received to process it.",
    # ---------------------------------------------------------------- phishing / billing
    "Your {service} payment failed. Update your billing details within {hours} hours to avoid suspension: {url_bad}",
    "Apple ID: Your account has been locked for security reasons. Confirm your details at {url_bad}",
    "Your mailbox storage is full. Incoming emails will be deleted. Click here to upgrade for free: {url_bad}",
    "Microsoft 365: Your password expires today. Keep your current password by signing in here {url_bad}",
    "{service}: We couldn't process your last payment. Please update your payment method {url_bad}",
    "PayPal: We've limited your account access. Restore it by confirming your information at {url_bad}",
    "Your {amount} cashback is ready. Reply with the verification code we sent you to receive it.",
    "Hey it's me, I accidentally sent my verification code to your number, can you send it back to me please?",
    # ---------------------------------------------------------------- prize
    "Congratulations! You have been selected as the lucky winner of {amount} in our anniversary draw. Claim at "
    "{url_bad}",
    "You've won a brand new iPhone 16! Pay only {amount} shipping to receive your gift: {url_bad}",
    "Your number won {amount} in the WhatsApp lucky draw. Contact {phone} to claim your prize.",
    # ---------------------------------------------------------------- jobs
    "Hello, we are hiring part-time staff. Earn {amount} per day by liking YouTube videos. Contact HR on Telegram "
    "{url_bad}",
    "Work from home opportunity! Daily salary {amount}, no experience needed. WhatsApp {phone} now",
    "Hi, I'm {name} from a recruitment agency. Your profile was selected for an online job, earn {amount} daily. "
    "Reply YES to know more.",
    "Congratulations, you are selected for a product review job. Pay a registration fee of {amount} to start earning.",
    # ---------------------------------------------------------------- investment
    "Invest {amount} today and get guaranteed 30% weekly returns. Join our VIP crypto trading group: {url_bad}",
    "Double your Bitcoin in 24 hours! Send BTC to our wallet and receive twice the amount back. Limited slots.",
    "Exclusive stock tips with guaranteed profit. Join our WhatsApp group now {url_bad}",
    # ---------------------------------------------------------------- tech support
    "WARNING: Your device is infected with 3 viruses. Call Microsoft support at {phone} immediately to remove them.",
    "Your Norton subscription has been renewed for {amount}. If you did not authorise this, call our refund "
    "department at {phone}",
    "Security alert: your phone has been hacked. Install AnyDesk and call {phone} so our technician can fix it.",
    # ---------------------------------------------------------------- government
    "IRS: You are eligible for a tax refund of {amount}. Submit your bank details to receive it: {url_bad}",
    "Income Tax Department: your refund of {amount} is approved. Verify your account number at {url_bad}",
    "Final notice: you have an unpaid toll of {amount}. Pay within {hours} hours to avoid a penalty: {url_bad}",
    "Your electricity will be disconnected tonight at 9:30 pm because your last bill was not updated. Call {phone} "
    "immediately.",
    "Police notice: a case has been registered against your Aadhaar number. Call {phone} immediately to avoid arrest.",
    # ---------------------------------------------------------------- gift card / boss / romance / extortion
    "Hi, are you available? I need a quick favour. Please buy 5 Google Play gift cards of {amount} each and send me "
    "the codes. I'm in a meeting. - {name}",
    "It's {name}, your manager. I need you to purchase Apple gift cards for a client urgently. Keep this between us.",
    "Hi, is this Jessica? We met at the conference last week. Nice to meet you anyway, where are you from?",
    "Sorry, wrong number. But you seem nice, can we be friends? I'm a crypto investor based in Singapore.",
    "I hacked your device and recorded you through your webcam. Pay {amount} in Bitcoin within 48 hours or I will "
    "send the video to all your contacts.",
    # ---------------------------------------------------------------- obfuscated
    "C0ngratulati0ns! U have w0n a FR33 g1ft card. Cl1ck {url_bad} to cla1m",
    "𝐔𝐑𝐆𝐄𝐍𝐓: 𝐘𝐨𝐮𝐫 𝐚𝐜𝐜𝐨𝐮𝐧𝐭 𝐰𝐢𝐥𝐥 𝐛𝐞 𝐬𝐮𝐬𝐩𝐞𝐧𝐝𝐞𝐝. Verify now {url_bad}",
    "F R E E  cash prize waiting for you!! cl@im n0w {url_bad}",
    # ---------------------------------------------------------------- family emergency ("Hi Mum")
    "Hi Mum, I dropped my phone and this is my new number. Can you send me {amount} for a bill? I'll pay you back "
    "tomorrow. Don't tell dad.",
    "Hey Dad it's me, my phone broke so I'm using a friend's. I need {amount} urgently for rent, please transfer it "
    "to this account.",
    "Hi it's {name}, this is my new number, save it. Are you free? I need a small favour urgently.",
    "Papa mera phone kharab ho gaya, ye mera naya number hai. Jaldi se {amount} bhej do, urgent hai",
    # ---------------------------------------------------------------- marketing spam
    "HUGE SALE!!! Get 80% OFF on all branded watches today only. Shop now {url_bad} Reply STOP to unsubscribe",
    "Get an instant personal loan of {amount} with no documents! Approval in 5 minutes. Apply now {url_bad}",
    "Hot singles in your area are waiting to chat with you. Sign up free {url_bad}",
    # ---------------------------------------------------------------- email-style
    "Dear Valued Customer,\n\nWe detected unusual activity on your {service} account and have temporarily restricted "
    "access.\n\nTo restore full access, please verify your information within {hours} hours by clicking the link "
    "below:\n{url_bad}\n\nFailure to do so will result in permanent account closure.\n\nThank you,\n{service} "
    "Security Team",
    "Hello,\n\nYou have received a secure document via DocuSign. Please review and sign the document: {url_bad}\n\n"
    "This link will expire in 24 hours.\n\nRegards,\nDocument Services",
    "Dear Beneficiary,\n\nI am a lawyer representing the estate of a late client who shares your surname. He left "
    "{amount} with no next of kin. I propose we share the funds. Please send your full name, phone number and bank "
    "details to proceed. Keep this strictly confidential.\n\nBarrister James Okafor",
    "Hi,\n\nPlease find attached invoice #{code} for {amount} which is overdue. Kindly make payment today to avoid "
    "legal action. Our updated bank details are in the attachment.\n\nAccounts Department",
    "Dear user,\n\nYour email account has exceeded its storage limit and you may not be able to send or receive new "
    "messages. Validate your mailbox now to get 50GB free storage: {url_bad}\n\nIT Helpdesk",
    # ---------------------------------------------------------------- Hindi / Hinglish
    "बधाई हो! आपने {amount} का इनाम जीता है। अभी {url_bad} पर क्लिक करके दावा करें।",
    "प्रिय ग्राहक, आपका {brand_bank} खाता आज बंद हो जाएगा। तुरंत केवाईसी अपडेट करें: {url_bad}",
    "आपका बिजली कनेक्शन आज रात 9:30 बजे काट दिया जाएगा। तुरंत {phone} पर कॉल करें।",
    "घर बैठे रोज़ {amount} कमाएं! सिर्फ़ वीडियो लाइक करें। अभी जुड़ें: {url_bad}",
    "Aapka {brand_bank} account band ho jayega. Turant KYC update karein {url_bad}",
    "Congratulations! Aapne {amount} ka inaam jeeta hai. Claim karne ke liye {url_bad} par click karein",
    "Ghar baithe {amount} daily kamayein, sirf YouTube videos like karo. Join karo {url_bad}",
    "Aapke number par {amount} ka cashback aaya hai, OTP bata kar abhi claim kare",
    # ---------------------------------------------------------------- Spanish / French / German / Portuguese
    "¡Felicidades! Has ganado un premio de {amount}. Reclámalo ahora en {url_bad}",
    "Su cuenta de {brand_bank} ha sido suspendida. Verifique sus datos inmediatamente: {url_bad}",
    "Su paquete está retenido. Pague la tarifa de envío de {amount} aquí: {url_bad}",
    "Félicitations ! Vous avez gagné un iPhone. Réclamez votre cadeau ici : {url_bad}",
    "Votre colis est en attente. Des frais de livraison de {amount} sont requis : {url_bad}",
    "Votre compte a été suspendu. Vérifiez votre identité immédiatement : {url_bad}",
    "Glückwunsch! Sie haben {amount} gewonnen. Jetzt hier einlösen: {url_bad}",
    "Ihr Konto wurde gesperrt. Bitte bestätigen Sie sofort Ihre Daten: {url_bad}",
    "Ihr Paket konnte nicht zugestellt werden. Zahlen Sie die Gebühr von {amount}: {url_bad}",
    "Parabéns! Você ganhou um prêmio de {amount}. Resgate agora: {url_bad}",
    "Sua conta foi bloqueada. Atualize seus dados imediatamente: {url_bad}",
    "Sua encomenda está retida. Pague a taxa de {amount} para liberar: {url_bad}",
]

HAM = [
    # ---------------------------------------------------------------- genuine notifications
    "Your OTP for login is {code}. It is valid for 10 minutes. Do not share this code with anyone. - {brand_bank}",
    "{code} is your verification code. Never share this code. If you didn't request it, ignore this message.",
    "Rs. {amt_small} debited from your {brand_bank} a/c XX{last4} on {day} via UPI. Not you? Call the number on the "
    "back of your card.",
    "Your Amazon order #{code} has been shipped and will arrive by {day}. Track it in the Amazon app.",
    "Your {courier} package was delivered today at {time}. Thank you for choosing us.",
    "Reminder: your dentist appointment is on {day} at {time}. Reply C to confirm or call the clinic to reschedule.",
    "Your electricity bill of {amount} for March has been generated. Due date {day}. Pay via the official app.",
    "Your {service} membership will renew on {day}. You can manage your plan anytime in account settings.",
    "Your Uber is arriving in 3 minutes. Look for a white Swift, number ending {last4}.",
    "Thanks for your payment of {amount}. Your receipt is available in your account.",
    "Your flight 6E 2134 to Mumbai departs at {time} from Terminal 2. Web check-in is now open.",
    "Your password was changed successfully. If this was you, no action is needed.",
    "Your shipment {code} is out for delivery today. Track it at {url_track}",
    "Your order has been shipped! Track your package here: {url_track}",
    "Your {service} payment of {amount} was successful. You can view the receipt in the {service} app.",
    "New sign-in to your account on a Windows device. If this was you, you can ignore this. Review activity: "
    "{url_official}",
    "Your monthly statement for card ending {last4} is ready. Log in to the {brand_bank} app to view it.",
    "INR {amt_small} spent on your {brand_bank} credit card XX{last4} at Swiggy on {day}. Available limit updated.",
    "Dear customer, your {brand_bank} fixed deposit of Rs {amt_small} has matured and been credited to your account.",
    "Your parcel from {courier} will be delivered on {day} between 9am and 1pm. No action needed.",
    "Hi {name}, your table for 4 at {time} on {day} is confirmed. See you soon!",
    "Your food order is on the way. Your delivery partner will reach you in 20 minutes.",
    "Payment of {amount} received for invoice #{code}. Thank you for your business.",
    "Salary of Rs. {amt_small} credited to your {brand_bank} account XX{last4}. Available balance updated.",
    # ---------------------------------------------------------------- personal
    "Hey, running about 10 minutes late, order me a coffee please?",
    "Happy birthday! Hope you have an amazing day, let's celebrate this weekend.",
    "Can you send me the photos from the trip when you get a chance?",
    "Mom wants to know if you're coming for dinner on {day}.",
    "Did you watch the match last night? What a finish!",
    "I left the keys under the mat, see you in the evening.",
    "Congratulations on your new job! So happy for you, you totally deserved it.",
    "We won the match today! Coach is taking the whole team out for pizza.",
    "Can you pay me back the {amount} for the concert tickets when you get a chance?",
    "Don't forget to bring your ID card tomorrow, the security is strict at the gate.",
    "The kids' school is closed on {day} because of the holiday.",
    "{name}, are you free for a quick call this evening? Want to ask about the flat.",
    # ---------------------------------------------------------------- work
    "Hi team, the sprint review is moved to {day} at {time}. Please update your tickets before then.",
    "Please find attached the Q3 report. Let me know if you have any questions.",
    "Can we push our 1:1 to tomorrow? Something urgent came up with the client.",
    "The build is failing on main, I'm looking into it now. Will update in an hour.",
    "Reminder: submit your timesheets by Friday 5pm.",
    "Thanks for the interview today. We'll get back to you with next steps by {day}.",
    "Your pull request was approved and merged: {url_good}",
    "Here's the link to the shared doc for tomorrow's planning: {url_good}",
    "Joining link for {day}'s standup: {url_good}",
    "Here are the slides from today's talk: {url_good}",
    "The recipe I told you about: {url_good}",
    "Can you review this before the meeting? {url_good}",
    "Saw this and thought of you {url_good}",
    "The Zoom link for the parent-teacher meeting on {day} is {url_good}",
    "Your workflow run failed on main. Details: {url_good}",
    "Reading for next week's class is posted here: {url_good}",
    "Track your order in the app or at {url_official}",
    "Here's the video I mentioned yesterday {url_good} – skip to 2:30",
    # ---------------------------------------------------------------- email-style
    "Hi {name},\n\nThanks for sending over the proposal. I've reviewed it with the team and we have a few small "
    "comments, mostly about the timeline in section 3.\n\nCould we set up a 30-minute call on {day} to go through "
    "them?\n\nBest,\nDaniel",
    "Hello everyone,\n\nJust a reminder that the office will be closed on {day} for maintenance. Please work from "
    "home that day and make sure your laptops are charged.\n\nThanks,\nFacilities Team",
    "Hi,\n\nYour order has been confirmed. You can view your order details and track delivery from your account on "
    "our website at any time.\n\nThank you for shopping with us!",
    "Dear parents,\n\nThe annual sports day will be held on {day}. Students should wear their house T-shirts and "
    "bring a water bottle.\n\nRegards,\nSchool Office",
    "Hi {name},\n\nAttached is the invoice for last month's design work ({amount}). Payment terms are 30 days as "
    "agreed. Let me know if anything needs changing.\n\nCheers,\nMaya",
    "Hello,\n\nWe noticed a new sign-in to your account from Chrome on Windows. If this was you, you don't need to do "
    "anything. If not, open the app and review your security settings.\n\nThe Accounts Team",
    "Hi all,\n\nGreat work on the launch last week! The numbers look really good. I'll share a full summary at the "
    "all-hands on {day}.\n\nThanks,\n{name}",
    "Hey {name},\n\nAre you still coming to the reunion? We booked a table for 12 at 8 pm. Let me know so I can "
    "update the count.\n\nSee you!",
    # ---------------------------------------------------------------- Hindi / Hinglish
    "नमस्ते, कल शाम 6 बजे मीटिंग है। कृपया समय पर आ जाना।",
    "माँ, मैं घर पहुँच गया हूँ। खाना खा लिया है।",
    "आपका ओटीपी {code} है। इसे किसी के साथ साझा न करें। - {brand_bank}",
    "आपका ऑर्डर कल तक डिलीवर हो जाएगा। धन्यवाद!",
    "Bhai kal cricket khelne chalega? {time} baje ground pe milte hain",
    "Mummy ne bola hai shaam ko sabzi le aana, aur doodh bhi",
    "Kal ki class cancel ho gayi hai, sir ne group pe bataya",
    "Meeting {time} baje shift ho gayi hai, sabko inform kar dena",
    # ---------------------------------------------------------------- Spanish / French / German / Portuguese
    "Hola, ¿nos vemos mañana a las {time} para el café?",
    "Te envío el informe del proyecto, avísame si tienes comentarios.",
    "Gracias por la cena de anoche, lo pasamos muy bien.",
    "Salut, on se retrouve à {time} devant le cinéma ?",
    "Merci pour ton aide hier, c'était super.",
    "La réunion de lundi est reportée à mardi matin.",
    "Hallo, treffen wir uns morgen um {time} im Büro?",
    "Danke für die Einladung, wir kommen gerne.",
    "Kannst du bitte Brot und Milch mitbringen?",
    "Oi, vamos almoçar amanhã ao meio-dia?",
    "Obrigado pela ajuda com a mudança, você é demais!",
    "A reunião foi remarcada para sexta-feira às {time}.",
]


# More templates (new scam types, scams without links, alarming-but-genuine messages).
try:
    from modern_templates_extra import EXTRA_HAM, EXTRA_SLOTS, EXTRA_SPAM
except ImportError:  # imported as data.make_modern_dataset
    from data.modern_templates_extra import EXTRA_HAM, EXTRA_SLOTS, EXTRA_SPAM
# Training-only templates: their group ids start with "t" and never go into the test set.
try:
    from modern_templates_train import TRAIN_HAM, TRAIN_SPAM
    from modern_templates_train2 import TRAIN_HAM_2, TRAIN_SPAM_2
    from modern_templates_train3 import TRAIN_HAM_3
    from modern_templates_train4 import TRAIN_HAM_4, TRAIN_SPAM_4
except ImportError:
    from data.modern_templates_train import TRAIN_HAM, TRAIN_SPAM
    from data.modern_templates_train2 import TRAIN_HAM_2, TRAIN_SPAM_2
    from data.modern_templates_train3 import TRAIN_HAM_3
    from data.modern_templates_train4 import TRAIN_HAM_4, TRAIN_SPAM_4

for _key, _values in EXTRA_SLOTS.items():
    SLOTS[_key] = SLOTS[_key] + [v for v in _values if v not in SLOTS[_key]]
SPAM = SPAM + EXTRA_SPAM
HAM = HAM + EXTRA_HAM
TRAIN_SPAM = TRAIN_SPAM + TRAIN_SPAM_2 + TRAIN_SPAM_4
TRAIN_HAM = TRAIN_HAM + TRAIN_HAM_2 + TRAIN_HAM_3 + TRAIN_HAM_4


def expand(template: str, rng: random.Random) -> str:
    out = template
    for key, values in SLOTS.items():
        while "{" + key + "}" in out:
            out = out.replace("{" + key + "}", rng.choice(values), 1)
    return out


def build(seed: int = 7) -> list[tuple[str, str, str]]:
    rng = random.Random(seed)
    rows, seen = [], set()
    for label, templates, prefix in (("spam", SPAM, "s"), ("ham", HAM, "h"),
                                     ("spam", TRAIN_SPAM, "ts"), ("ham", TRAIN_HAM, "th")):
        for i, template in enumerate(templates):
            for _ in range(VARIANTS):
                text = expand(template, rng)
                if text not in seen:
                    seen.add(text)
                    # Group id from the template itself, so it stays the same when templates are added.
                    group = prefix + hashlib.md5(template.encode("utf-8")).hexdigest()[:8]
                    rows.append((label, text, group))
    return rows


def main() -> None:
    rows = build()
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["label", "text", "group"])
        writer.writerows(rows)
    n_spam = sum(r[0] == "spam" for r in rows)
    print(f"Wrote {len(rows)} messages ({n_spam} spam, {len(rows) - n_spam} ham) to {OUT}")


if __name__ == "__main__":
    main()
