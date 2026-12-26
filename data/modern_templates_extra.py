"""More modern templates for make_modern_dataset.py (added December 2026).

Focus: scam types the first set lacked, scams with no link at all (only talk, a phone number or a
payment request), and genuine messages that look alarming (real fraud alerts, real fines, real
refunds) so the false-alarm rate is measured on hard cases too.
"""

EXTRA_SLOTS = {
    "name": ["Arjun", "Emily", "Neha", "Carlos", "Aisha", "Tom", "Meera", "Lucas", "Sofia", "Vikram"],
    "brand_bank": ["Kotak Bank", "Punjab National Bank", "Bank of Baroda", "Yes Bank", "Lloyds", "NatWest",
                   "Bank of America", "Citi"],
    "courier": ["Blue Dart", "Delhivery", "Ekart", "Canada Post", "Australia Post", "DPD"],
    "service": ["Instagram", "Facebook", "WhatsApp", "Google", "Hotstar", "YouTube Premium", "Adobe"],
    "url_bad": [
        "https://fastag-recharge-kyc.in.net/update", "http://echallan-parivahan.top/pay",
        "https://epfo-claim-status.live/withdraw", "http://olx-payment-receive.xyz/qr",
        "https://irs-gov-refund.info/claim", "https://hmrc-tax-rebate.uk-claim.co/refund",
        "http://dvla-vehicle-tax.online/renew", "https://mygov-au-refund.click/login",
        "https://ezpass-unpaid-toll.com-pay.icu", "http://instagram-copyright-appeal.site/form",
        "https://meta-business-support.help/verify", "https://binance-airdrop-bonus.top/claim",
        "http://lic-policy-bonus.co.in.net/check", "https://aadhaar-update-online.store/kyc",
        "https://jio-5g-upgrade.shop/sim", "http://is.gd/xR4kLm", "https://shorturl.at/kpQ29",
        "https://wa.me/917000012345", "http://scholarship-2027-apply.site/form",
        "https://steam-gift-free.gift/redeem", "https://docs-share-secure.webflow.io/view",
    ],
    "phone": ["+91 91234 56780", "+92 300 1234567", "+234 803 555 0100", "+44 20 7946 0958", "1800 555 0199",
              "+1 (646) 555-0123"],
    "amount": ["₹49,999", "Rs. 2,50,000", "$3,000", "£75", "€450", "₹1,49,000", "$12,500", "AUD 380"],
}

EXTRA_SPAM = [
    # ---------------------------------------------------------------- digital arrest / police / courier drugs
    "This is the Mumbai Cyber Crime cell. A parcel in your name containing illegal drugs was seized by customs. Stay "
    "on video call and do not tell anyone, or you will be arrested today. Call {phone}.",
    "CBI notice: your Aadhaar is linked to a money laundering case. You are under digital arrest. Transfer {amount} "
    "to the RBI verification account to clear your name.",
    "{courier} here. Your parcel to Taiwan was stopped with 5 passports and drugs inside. Press 1 to talk to the "
    "narcotics officer now.",
    "Your mobile number will be disconnected in 2 hours by TRAI because it was used for illegal activity. Press 9 or "
    "call {phone} to avoid this.",
    "Delhi Police: an FIR has been filed against you. To settle the matter without court, pay {amount} today. "
    "Contact Inspector Sharma on {phone}.",
    # ---------------------------------------------------------------- vehicle / FASTag / tolls / fines
    "Your FASTag KYC has expired and will be blacklisted today. Update now to avoid double toll charges: {url_bad}",
    "e-Challan: a traffic violation of {amount} is pending on your vehicle. Pay within {hours} hours to avoid court "
    "action: {url_bad}",
    "E-ZPass: you have an unpaid toll balance of {amount}. Pay now to avoid a late fee of $50: {url_bad}",
    "DVLA: your vehicle tax payment failed. Update your payment details today or your car will be clamped {url_bad}",
    "Your vehicle insurance expires tonight. Renew in 1 minute and get 70% off, only today: {url_bad}",
    # ---------------------------------------------------------------- UPI / OLX / QR
    "Hi, I'm interested in the sofa you listed on OLX. I'll pay {amount} in advance. Please scan this QR code to "
    "receive the money: {url_bad}",
    "I am an army officer posted at the border, I want to buy your item. I sent a collect request of {amount}, "
    "approve it with your UPI PIN to receive payment.",
    "You have received {amount} from PhonePe cashback. Enter your UPI PIN to add it to your account.",
    "Sorry, I sent {amount} to your Paytm by mistake. Please return it to my number {phone}, it was my medical "
    "money.",
    "Refund of {amount} for your cancelled order is ready. Approve the request in your UPI app with your PIN.",
    # ---------------------------------------------------------------- Aadhaar / PAN / PF / SIM / LIC / gas
    "Your EPF withdrawal of {amount} is on hold. Update your bank details at {url_bad} to release the money.",
    "Aadhaar update: your card will be deactivated in {hours} hours. Re-verify with OTP here {url_bad}",
    "Upgrade your SIM to 5G for free! Reply with the 20-digit number on the back of your SIM card.",
    "Your LIC policy bonus of {amount} is ready to be paid. Pay a processing fee of {amt_small} to release it.",
    "Indane: your gas connection will be stopped tomorrow due to pending KYC. Call our officer on {phone} now.",
    "Your PAN is blocked by the Income Tax Department. Click to unblock immediately: {url_bad}",
    "Government scheme: get {amount} under PM Yojana for free. Register now with your Aadhaar and bank details "
    "{url_bad}",
    # ---------------------------------------------------------------- foreign government / tax
    "HMRC: you are due a tax refund of {amount}. Claim it before {day} at {url_bad}",
    "myGov: you have a pending tax refund. Verify your identity to receive it: {url_bad}",
    "Canada Revenue Agency: your account is under review. Failure to call {phone} will result in an arrest "
    "warrant.",
    "Social Security Administration: your SSN has been suspended due to suspicious activity. Call {phone} "
    "immediately.",
    "Your student loan has been approved for full forgiveness. Call {phone} today to finish the paperwork before "
    "the deadline.",
    "NHS: you have been in close contact with someone who tested positive. Order your test kit for {amount} here "
    "{url_bad}",
    # ---------------------------------------------------------------- social media / accounts
    "Instagram: your account will be deleted within {hours} hours for copyright infringement. Appeal here: {url_bad}",
    "Meta Business: your page violates our policy and will be disabled. Verify ownership now: {url_bad}",
    "WhatsApp: your account will expire today. Forward this message to 10 contacts or pay {amt_small} to keep it.",
    "Someone tried to log in to your {service} account from Russia. If this wasn't you, reply with the code we sent "
    "you to secure it.",
    "Your {service} account has been reported. Send us the 6-digit code you received to prove you are the owner.",
    "Hi! I accidentally reported your account, please message the support team at {url_bad} before it gets banned.",
    "Your domain will expire today and your website and emails will stop working. Renew now for {amount}: {url_bad}",
    # ---------------------------------------------------------------- crypto / pig butchering / investment
    "Binance: you are eligible for a {amount} airdrop. Connect your wallet to claim before it expires: {url_bad}",
    "Hi {name}, my uncle works at a big trading firm. He shared a tip, this coin will 10x next week. I made "
    "{amount} already, want me to show you how?",
    "I made {amount} last month with the forex platform my mentor uses. Deposit just $200 and I'll guide you step "
    "by step.",
    "Join our stock market WhatsApp group led by a SEBI-registered expert. 100% accuracy, 5 free tips daily {url_bad}",
    "Your crypto wallet has been compromised. Move your funds to this secure wallet immediately: {url_bad}",
    "Elon Musk is giving away 5,000 BTC! Send 0.1 BTC and get 1 BTC back instantly. Only today.",
    "Earn 3% per day guaranteed with our AI trading bot. Minimum deposit {amount}. Withdraw anytime.",
    # ---------------------------------------------------------------- jobs / tasks / rent / loans
    "Hi, this is {name} from Amazon HR. We have a part-time remote role paying {amount} a week. Message me on "
    "WhatsApp {phone} to begin.",
    "Task 1 complete! Your commission of {amt_small} is credited. To unlock the next VIP task, deposit {amount} "
    "first.",
    "Hotel review job: rate 3 hotels on Google and earn {amt_small} per review. Paid daily to your bank. Join "
    "{url_bad}",
    "You have been shortlisted for a job in Canada with visa sponsorship. Pay the processing fee of {amount} to "
    "confirm your seat.",
    "The flat is available, but many people want it. Send a deposit of {amount} today to hold it, I'm abroad so you "
    "can view it after.",
    "Your loan of {amount} is pre-approved without CIBIL check. Pay {amt_small} insurance fee to get the money in 10 "
    "minutes.",
    "You didn't repay your loan. If you don't pay {amount} today, we will send your photos to all your contacts.",
    "Congratulations, your scholarship of {amount} has been approved. Pay the registration fee to receive the "
    "funds: {url_bad}",
    # ---------------------------------------------------------------- customer care / refunds / tech support
    "Thank you for calling Amazon customer care. To process your refund of {amount}, please install AnyDesk and "
    "share the 9-digit code.",
    "Your Flipkart order could not be delivered. Call our customer care at {phone} for a full refund today.",
    "We have refunded {amount} to your account by mistake. Please send it back or your account will be frozen.",
    "Your computer has been locked due to suspicious activity. Do not shut down. Call Windows support at {phone}.",
    "Geek Squad: your annual plan has been renewed for {amount}. To cancel and get a refund, call {phone} within "
    "24 hours.",
    "McAfee: your protection has expired. Your device is at risk. Renew now with 80% off: {url_bad}",
    "PayPal: you sent {amount} to a crypto exchange. If you did not make this payment, call {phone} now.",
    # ---------------------------------------------------------------- business email compromise / invoices
    "Hi, it's {name} (CEO). I'm in a board meeting. Please process an urgent wire transfer of {amount} to a new "
    "vendor today. I'll send details. Don't call, reply here.",
    "Hello, please note our bank details have changed. Kindly send all future payments for invoice #{code} to the "
    "new account attached.",
    "Dear finance team,\n\nOur auditors have asked us to update the payment account on file. Please confirm the "
    "change and pay the outstanding {amount} today to avoid service interruption.\n\nRegards,\nAccounts Receivable",
    "You have a new voicemail (0:42) from {phone}. Listen here: {url_bad}",
    "{name} shared a file with you: 'Salary revision 2027.pdf'. Sign in with your email password to view: {url_bad}",
    "HR Department: please review and acknowledge the updated holiday policy before {day} by logging in here "
    "{url_bad}",
    "Your Office 365 account will be deactivated today. Click here to keep using it: {url_bad}",
    # ---------------------------------------------------------------- romance / sextortion / emergencies
    "My love, I'm stuck at the airport in Dubai and customs are holding my bag. I need {amount} urgently, I'll pay "
    "you back when we meet.",
    "Hello dear, I am a US soldier on peace mission. I have a box of {amount} that I want to send to you for safe "
    "keeping.",
    "I have your private photos from your chat. Pay {amount} or I will post them on your Instagram and send to "
    "your family.",
    "Grandma, it's me. I'm in trouble with the police after an accident. Please don't tell Mum, I need {amount} for "
    "bail.",
    "Hi, your son had an accident and is in hospital. We need {amount} for the operation right now. Send to this "
    "account.",
    "Hello, this is your nephew, I changed my number. I'm stuck abroad and lost my wallet. Can you send {amount}?",
    # ---------------------------------------------------------------- lotteries / surveys / gifts
    "KBC lottery: your number won {amount}. To claim, call our manager on WhatsApp {phone} and pay the tax first.",
    "You have been chosen for our customer survey. Complete 3 questions and get a {amount} gift card: {url_bad}",
    "Congratulations! You are our 1,000,000th visitor. Claim your free Samsung Galaxy now: {url_bad}",
    "Your Steam account has received a free gift. Redeem it before it expires: {url_bad}",
    "Amazon: you have unclaimed reward points worth {amount}. Redeem before midnight {url_bad}",
    "Charity appeal: help flood victims today. Send any amount to this UPI ID and get a tax certificate. Every "
    "rupee counts!",
    # ---------------------------------------------------------------- no link, just talk
    "Hello, how are you? I got your number from a friend. Are you interested in a business opportunity?",
    "Hi, is this the owner of this number? I have a parcel for you but need your address and a small fee to deliver "
    "it.",
    "Dear sir, your bank account is about to be frozen. Please share your card number and expiry date to verify.",
    "Hello, I am calling from your electricity board. Your meter needs an urgent update. Please pay {amt_small} "
    "now on {phone}.",
    "Good news! You are eligible for a lower credit card interest rate. Reply YES with your card number to apply.",
    "We noticed a payment of {amount} on your card. If you didn't make it, reply with your full card number so we "
    "can block it.",
    # ---------------------------------------------------------------- obfuscated / disguised
    "Y0ur acc0unt has b33n l0cked. V3rify n0w at {url_bad}",
    "U.R.G.E.N.T: your p@ckage is on h0ld, pay the f.e.e. here {url_bad}",
    "𝘠𝘰𝘶 𝘸𝘰𝘯 {amount}! Claim at {url_bad}",
    "Cl\u200bick to cla\u200bim your re\u200bward: {url_bad}",
    # ---------------------------------------------------------------- Hindi / Hinglish
    "आपका फास्टैग केवाईसी समाप्त हो गया है। ब्लैकलिस्ट होने से बचने के लिए अभी अपडेट करें: {url_bad}",
    "साइबर क्राइम विभाग: आपके नाम पर केस दर्ज है। गिरफ़्तारी से बचने के लिए तुरंत {phone} पर कॉल करें।",
    "बेटा, मेरा एक्सीडेंट हो गया है, अस्पताल में हूँ। तुरंत {amount} इस नंबर पर भेज दो।",
    "आपको {amount} का लोन मंज़ूर हुआ है। प्रोसेसिंग फ़ीस {amt_small} रुपये जमा करें।",
    "Aapka FASTag block ho jayega, turant KYC update karo {url_bad}",
    "Sir aapka parcel customs mein ruka hai, {amt_small} rupaye fee bhejo warna return ho jayega",
    "Main army mein hoon, aapka saaman khareedna hai. Paise lene ke liye ye QR scan karo {url_bad}",
    "Ghar baithe part time job, roz {amount} kamao. Sirf Telegram par message karo {url_bad}",
    "Aapke account mein galti se {amount} aa gaye hain, please wapas bhej do is number par {phone}",
    "Bijli vibhag: aapka connection aaj raat kat jayega. Turant officer se baat karein {phone}",
    "Aapka Aadhaar band hone wala hai, OTP batakar abhi verify karwa lijiye",
    # ---------------------------------------------------------------- Spanish
    "Hola, soy de soporte de {service}. Su cuenta será eliminada. Envíenos el código que le llegó por SMS.",
    "Tiene una multa de tráfico pendiente de {amount}. Pague hoy para evitar recargos: {url_bad}",
    "Mamá, se me rompió el móvil, este es mi número nuevo. ¿Me puedes transferir {amount}? Es urgente.",
    "Trabajo desde casa: gane {amount} al día dando me gusta a vídeos. Escríbanos por WhatsApp {phone}",
    "Su tarjeta ha sido bloqueada por seguridad. Llame al {phone} y facilite el PIN para desbloquearla.",
    # ---------------------------------------------------------------- French
    "Ameli : votre carte Vitale expire. Commandez la nouvelle carte pour {amt_small} € ici : {url_bad}",
    "Vous avez une amende impayée de {amount}. Réglez-la sous 48 h pour éviter une majoration : {url_bad}",
    "Maman, j'ai cassé mon téléphone, voici mon nouveau numéro. Peux-tu m'envoyer {amount} ? C'est urgent.",
    "Votre compte {service} sera supprimé. Envoyez-nous le code reçu par SMS pour le conserver.",
    "Gagnez {amount} par jour depuis chez vous, sans expérience. Contactez-nous sur Telegram {url_bad}",
    # ---------------------------------------------------------------- German
    "Hallo Mama, das ist meine neue Nummer. Kannst du mir schnell {amount} überweisen? Erkläre ich später.",
    "Ihre Sparkasse: Ihr pushTAN-Verfahren läuft ab. Jetzt aktualisieren, sonst wird Ihr Konto gesperrt: {url_bad}",
    "Sie haben eine offene Mautgebühr von {amount}. Zahlen Sie jetzt, um Strafgebühren zu vermeiden: {url_bad}",
    "Nebenjob von zu Hause: verdienen Sie {amount} pro Tag. Schreiben Sie uns auf WhatsApp {phone}",
    # ---------------------------------------------------------------- Portuguese
    "Mãe, troquei de número. Pode me fazer um Pix de {amount}? Te devolvo amanhã.",
    "Receita Federal: seu CPF será cancelado. Regularize agora: {url_bad}",
    "Você tem uma multa de trânsito pendente de {amount}. Pague hoje com desconto: {url_bad}",
    "Trabalhe de casa e ganhe {amount} por dia curtindo vídeos. Chame no WhatsApp {phone}",
]

EXTRA_HAM = [
    # ---------------------------------------------------------------- genuine alerts that look alarming
    "{brand_bank} fraud alert: did you try to spend {amount} at an online store? Reply Y if yes or N if no. We will "
    "never ask for your PIN or OTP.",
    "We've blocked your card ending {last4} after a suspicious payment. To unblock it, open the {brand_bank} app or "
    "call the number on the back of your card.",
    "Your FASTag balance is low (Rs {amt_small}). Recharge through your bank's app to avoid toll penalties.",
    "e-Challan generated for vehicle ending {last4}: over-speeding, Rs {amt_small}. Pay only on the official "
    "Parivahan portal or app.",
    "Income Tax Department: your refund of Rs {amt_small} for AY 2026-27 has been credited to your bank account "
    "ending {last4}.",
    "Your EPF passbook has been updated. Employer contribution of Rs {amt_small} credited for {day}.",
    "Your Aadhaar was used for authentication today at {time}. If this wasn't you, lock your biometrics in the "
    "official mAadhaar app.",
    "Your SIM will stop receiving SMS for 24 hours because you requested a SIM swap. If you didn't, visit your "
    "nearest store with ID.",
    "Your policy premium of {amount} is due on {day}. Pay through the official LIC app or website to keep your cover "
    "active.",
    "Your gas cylinder booking (ref {code}) is confirmed and will be delivered within 2 days.",
    "HMRC: your tax return for 2025-26 has been received. You don't need to do anything else.",
    "Your passport application has been received. Your appointment is on {day} at {time} at the Passport Seva "
    "Kendra.",
    "Your toll account was charged {amount} for trips this week. View your statement in the official app.",
    "Your package from {courier} has a customs charge of {amount}. Pay only in the {courier} app or on its "
    "official website; we never ask by text message.",
    "We noticed a sign-in from a new device. If this was you, you don't need to do anything. If not, change your "
    "password in the {service} app.",
    "Your {service} password was reset at {time}. If you didn't do this, go to the app's security settings.",
    "Your card ending {last4} will expire next month. Your new card has been dispatched to your registered address.",
    "Your UPI ID has been linked to your {brand_bank} account. If you did not do this, call your bank's helpline "
    "printed on your card.",
    "Payment request declined: you did not approve the collect request. Never enter your UPI PIN to receive money.",
    "Refund of {amount} for order #{code} has been initiated and will reach your original payment method in 5-7 "
    "days. No action needed.",
    "Your Netflix plan is changing to {amount} a month from {day}. You can change or cancel your plan in Account.",
    "Your domain example-studio.com renews automatically on {day}. Manage it from your account dashboard.",
    "Reminder: your car insurance expires on {day}. Renew through your insurer's app or your agent.",
    # ---------------------------------------------------------------- genuine messages about money / prizes
    "Congrats, you won the office quiz! The prize is a {amount} voucher, HR will hand it over on {day}.",
    "Your team won first place in the hackathon! Prize money of {amount} will be transferred by the organisers "
    "next week.",
    "Hey, can you send me {amt_small} for the pizza? I'll add you to the splitwise group.",
    "Rent for this month is {amount}, transfer it to the usual account by the 5th please.",
    "Splitwise: {name} added an expense 'Goa trip' of {amount}. You owe {amt_small}.",
    "Your salary slip for this month is available on the HR portal.",
    "Your cashback of Rs {amt_small} has been credited to your Amazon Pay balance for order #{code}.",
    "Your mutual fund SIP of Rs {amt_small} was processed successfully on {day}.",
    "Thanks for donating {amount} to the school library fund. Your receipt is attached.",
    "Lottery results are out! Sadly our office pool didn't win this time, better luck next week.",
    "Dad, I got the scholarship! They're paying {amount} towards my fees this year.",
    "The deposit for the flat is {amount}, payable after we sign the agreement on {day}.",
    "Your loan EMI of {amount} will be debited from your account on {day}.",
    "Hey {name}, I paid you back the {amt_small} I owed you. Check your account!",
    # ---------------------------------------------------------------- jobs / work / school
    "Hi {name}, thanks for applying. We'd like to invite you to an interview on {day} at {time}. Please confirm a "
    "time that works.",
    "Your offer letter is attached. Please sign and return it by {day}. There is no fee at any stage of our "
    "hiring.",
    "The client approved the budget. Let's start the project on {day}.",
    "Can you share the updated slides before the board meeting? {url_good}",
    "Your leave for {day} has been approved by your manager.",
    "IT notice: we will never ask for your password. Please report suspicious emails with the Report button.",
    "Payroll reminder: update your tax declarations on the HR portal by {day}.",
    "The exam timetable has been published on the school website. First exam is on {day}.",
    "Parent-teacher meeting on {day} at {time}. Please bring your child's diary.",
    "Fees for the next term are due on {day}. Pay through the school's official app or at the office.",
    "Your library book is due back on {day}. You can renew it once online.",
    "Practice is cancelled today because of the rain. See you all on {day}.",
    "Your certificate for completing the course is ready. Download it from your dashboard: {url_good}",
    "Your research paper was accepted! Reviews are attached. Camera-ready deadline is {day}.",
    "Your vaccination appointment is confirmed for {day} at {time} at the city clinic.",
    "Reminder from the clinic: your blood test results are ready. Please see the doctor on {day}.",
    # ---------------------------------------------------------------- personal / family
    "I reached home safely, will call you after dinner.",
    "Mum, my phone battery is about to die, I'll call you from the hostel landline in 10 minutes.",
    "Can you pick up the kids from school today? I'm stuck in a meeting till {time}.",
    "Don't forget it's Grandpa's birthday on {day}! I'm ordering the cake.",
    "The plumber is coming at {time} tomorrow, can someone be home?",
    "We're out of milk and eggs, can you grab some on your way back?",
    "Happy anniversary to my favourite people! Dinner is on us this weekend.",
    "Got a new number, it's still me, {name}. Save this one, the old SIM stopped working.",
    "Heading to the gym, want to join? I'll be there by {time}.",
    "The wedding photos are finally here, have a look: {url_good}",
    "Can we reschedule our call to {day}? Something came up at work.",
    "Thanks for lending me your notes, I'll return them at college tomorrow.",
    "Your pizza order has been placed and will arrive in 30 minutes.",
    "Movie night at my place on {day}? I'll make popcorn.",
    "Bro the match starts at {time}, come over early.",
    "I sent you the address on maps, see you at the cafe.",
    "Did you get home okay? Text me when you're back.",
    "The doctor said it's just a cold, nothing serious. Resting today.",
    # ---------------------------------------------------------------- email-style genuine
    "Hi {name},\n\nJust confirming our meeting on {day} at {time}. I'll send a calendar invite shortly. Let me know "
    "if you need to move it.\n\nThanks,\nPriya",
    "Dear customer,\n\nYour statement for this month is now available. Log in to online banking or the app to view "
    "it. For your security, this email contains no links.\n\n{brand_bank}",
    "Hello,\n\nThanks for your order! We've received your payment of {amount}. You'll get another email when it "
    "ships.\n\nThe Shop Team",
    "Hi team,\n\nThe quarterly all-hands is on {day}. The agenda is in the shared drive. Please submit questions in "
    "advance.\n\nBest,\nPeople Team",
    "Dear {name},\n\nYour appointment with Dr. Mehta is confirmed for {day} at {time}. Please arrive 10 minutes "
    "early and bring any previous reports.\n\nCity Hospital",
    "Hi,\n\nYour subscription has been cancelled as requested. You will keep access until the end of the billing "
    "period. We hope to see you again.\n\nSupport",
    "Hello {name},\n\nYour invoice #{code} for {amount} is attached. It's due within 30 days. Our bank details are "
    "the same as before.\n\nThanks,\nAccounts",
    "Hi everyone,\n\nThe office will be closed on {day} for the festival. Enjoy the long weekend!\n\nAdmin",
    "Dear applicant,\n\nThank you for your interest. Unfortunately we have decided not to move forward this time. "
    "We wish you the best in your search.\n\nRecruiting Team",
    "Hi {name},\n\nWelcome aboard! Your laptop will be ready on your first day, {day}. Your manager will meet you at "
    "reception at {time}.\n\nHR",
    # ---------------------------------------------------------------- Hindi / Hinglish
    "आपके {brand_bank} खाते से Rs {amt_small} कटे हैं। अगर यह आपने नहीं किया तो कार्ड के पीछे दिए नंबर पर कॉल "
    "करें।",
    "कल स्कूल की छुट्टी है, बच्चों को बता देना।",
    "पापा, मैं हॉस्टल पहुँच गया। कल फ़ोन करूँगा।",
    "आपकी दवाई की दुकान पर ऑर्डर तैयार है, शाम तक ले जाइए।",
    "बधाई हो! आपकी बेटी ने परीक्षा में पहला स्थान पाया है।",
    "Bhai paise bhej diye maine, {amt_small} rupaye, check kar lena",
    "Aaj office se late aaunga, khana mat banana",
    "Didi ki shaadi ki date fix ho gayi, {day} ko hai",
    "Kal subah {time} baje gym chalna hai, yaad rakhna",
    "Tera parcel aa gaya hai, guard ke paas rakha hai",
    "Exam ka result aa gaya, 85% aaye hain!",
    "Doctor ne bola sab normal hai, chinta mat karo",
    "Naya number hai mera, purana wala kharab ho gaya. Save kar lo - {name}",
    # ---------------------------------------------------------------- Spanish
    "Tu pedido #{code} ha sido enviado y llegará el {day}.",
    "Mamá, ya llegué a casa. Mañana te llamo.",
    "La reunión de hoy se cambia a las {time}, avisa al equipo.",
    "Su cita médica está confirmada para el {day} a las {time}.",
    "Te devolví los {amt_small} euros que te debía, revisa tu cuenta.",
    # ---------------------------------------------------------------- French
    "Votre commande #{code} a été expédiée. Livraison prévue le {day}.",
    "Coucou, je suis bien arrivée, je t'appelle ce soir.",
    "Le cours de demain est annulé, le prof est malade.",
    "Votre rendez-vous chez le dentiste est confirmé pour le {day} à {time}.",
    "Je t'ai remboursé les {amt_small} euros pour le restaurant.",
    # ---------------------------------------------------------------- German
    "Ihre Bestellung #{code} wurde versandt und kommt am {day} an.",
    "Bin gut angekommen, melde mich morgen.",
    "Das Meeting heute ist auf {time} verschoben.",
    "Ihr Arzttermin am {day} um {time} ist bestätigt.",
    "Hab dir die {amt_small} Euro zurücküberwiesen, danke nochmal!",
    # ---------------------------------------------------------------- Portuguese
    "Seu pedido #{code} foi enviado e chega no dia {day}.",
    "Mãe, cheguei bem. Amanhã te ligo.",
    "A aula de amanhã foi cancelada.",
    "Sua consulta está confirmada para {day} às {time}.",
    "Te mandei os {amt_small} reais que eu te devia.",
]
