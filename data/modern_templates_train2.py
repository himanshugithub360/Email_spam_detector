"""More training-only templates (never placed in the test set).

Chosen from weak spots found by cross-validation on the training side only: link-free chat scams, family
impersonation, gift-card favours, advance deposits, code requests and non-English scams, each paired with
genuine messages on the same subjects. `python data/check_overlap.py` verifies that none of them is a
near copy of a test message, and templates telling the same story as a test message in other words were removed
by hand. Do the same for anything added here, or the test scores will look better than they are.
"""

TRAIN_SPAM_2 = [
    # family / friend impersonation
    "Mum this is my temporary number, the old phone fell in water. Are you busy? I need help paying something today",
    "Dad, save this number, mine is lost. I have to pay {amount} before tonight, can you do it and I'll return it Monday?",
    "Hi it's your son. I can't do online banking on this new phone yet. Could you pay an invoice of {amount} for me?",
    "{name} here, my WhatsApp got locked so I'm on this number now. Can you lend me {amount} until tomorrow? Bank app is down",
    "Don't call, my mic is broken. Just transfer {amount} to my friend's account and I'll explain tonight. Love you mum",
    "Bro I'm stuck at the airport, lost my wallet. Send {amount} on this account please, will pay you back tonight itself",
    # wrong number / friendship openers leading to investment
    "Hello, is this Dr. {name}'s clinic? Oh sorry, I must have saved the wrong number. You reply so kindly, what do you do?",
    "Hi {name}, are we still playing golf tomorrow? Oh, wrong person, my assistant gave me this number. Maybe it's fate, I'm Lina",
    "I found you in my contacts but can't remember where we met. I'm Anna, I run a fashion business in Hong Kong. And you?",
    "Sorry to bother you, I thought this was my horse riding coach. You seem friendly, do you have Telegram?",
    "Good morning dear, did you sleep well? My uncle is an analyst and his gold signals never lose. I can teach you",
    "We've been talking for weeks and I feel close to you. Let's build our future, open an account on the platform I use",
    "You can withdraw your profit after paying the 20% tax on it first. Send {amount} to customer service wallet",
    "Your trading account is frozen because of risk control. Deposit {amount} as security to unlock withdrawals",
    # romance and stories
    "My love, I'm on an oil rig and can't use my bank. Please help me with {amount} for the helicopter, I'll repay when home",
    "I sent you a parcel with gold, a phone and cash. The agent will contact you, please pay {amount} for its release dear",
    "I am a widow with cancer and wish to donate my late husband's {amount} to a God-fearing person. Reply for details",
    "I'm a doctor with the UN in Syria. I want to come and marry you but I need {amount} for my leave papers",
    # boss, gift cards, supplier
    "Are you at your desk? I'm in a meeting and can't talk. I need you to get some gift cards for clients, I'll reimburse you",
    "Send me pictures of the codes on the back of the cards once you scratch them. Keep it a surprise for the staff",
    "This is the CEO. Process a confidential wire of {amount} today for an acquisition. Do not discuss with anyone",
    "Please note our bank details have changed. Send all outstanding payments, including {amount}, to the new account below",
    "Hi, I'd like to change my salary account before the next payroll. What details do you need? Please do it today",
    "Kindly reply with your cell number, I have a quick task I need you to run for me discreetly. Sent from my iPhone",
    # deposits, rentals, sales
    "I can't show the apartment as I'm out of the country, but I'll post the keys once you pay the first month of {amount}",
    "The car is priced low because I'm moving. Pay {amount} token money and the transport company will deliver it to you",
    "Puppies for free adoption, just pay {amount} for transport and vaccination and we deliver tomorrow",
    "iPhone 16 at half price, customs seized stock. Advance {amount} only, rest on delivery. Very few pieces left",
    "PG room available near your college. Many students are asking, block it with {amount} on this UPI now, visit later",
    "I'm posted in the CISF and being transferred, selling my scooter cheap. Pay {amount} gate pass charge and it's yours",
    # code and remote access requests
    "Hi, I registered with your number by mistake. You'll get a 6 digit code by SMS, please forward it to me",
    "Can you vote for my niece in a contest? You'll receive a code, just tell me what it says",
    "I'm locked out of Instagram and picked you as a trusted friend. Send me the link you get in SMS, don't open it",
    "To get your refund install AnyDesk and tell our executive the 9 digit code shown on the screen",
    "Sir I'm calling from {brand_bank} card department. Your limit is increased to {amount}, tell me OTP to activate",
    "Dial *401*{phone}# to activate your free data offer from your operator",
    # tasks and jobs
    "Your task wallet shows {amount}. You must finish the merchant order by adding {amt_small} before you can withdraw",
    "We are hiring data entry staff, no interview. Registration kit costs {amt_small}, refundable with first salary",
    "Selected for airport ground staff! Pay {amt_small} for uniform and gate pass to receive your joining letter",
    "You breached the data entry contract. Pay {amount} penalty today or our lawyer files a court case against you",
    # loans, relief, benefits
    "Need cash? {amount} in your account in 5 minutes, bad credit welcome. Only the file charge of {amt_small} upfront",
    "You qualify for student debt cancellation under the new programme. Call {phone} before the deadline to enrol",
    "Your loan is overdue. Pay now or we'll send your edited photos to everybody in your contact list",
    "Medicare is giving out free back braces. Call {phone} and have your card number ready",
    "Donate for the earthquake children, even a small amount to this personal number helps. Forward to 10 people",
    "Your subsidy is stuck because your bank isn't linked. Tell our operator your card number and expiry to receive it",
    # threats
    "Your nephew has been caught with drugs, he is in our station. Send {amount} now if you want to settle quietly",
    # email style
    "Dear beneficiary,\n\nYour compensation fund of {amount} has been approved by the World Bank. Send your full name, address and phone to claim.\n\nBarrister {name}",
    "Hello,\n\nYour antivirus subscription renewed for {amount}. If you did not authorise this, call our billing team at {phone} within {hours} hours for a refund.\n\nBilling Department",
    "Your mailbox has exceeded its limit and incoming mail is on hold. Sign in here to release messages: {url_bad}",
    "A document was shared with you by HR: Salary revision. Sign in with your email password to view: {url_bad}",
    # Hindi / Hinglish
    "मम्मी, मेरा फोन खो गया है, यह नया नंबर है। अभी {amount} भेज दो, बाद में बताता हूँ।",
    "मैं पुलिस स्टेशन से बोल रहा हूँ, आपके बेटे को पकड़ा है। मामला निपटाने के लिए {amount} भेजो।",
    "आपके एटीएम कार्ड की वैधता समाप्त हो रही है। चालू रखने के लिए कार्ड नंबर और ओटीपी बताएं।",
    "आपका गैस कनेक्शन बंद होने वाला है। केवाईसी के लिए इस लिंक पर जाएं {url_bad}",
    "Bhaiya main {name}, number badal gaya hai. Hospital mein hoon, {amount} ki zarurat hai, abhi bhej do please",
    "Main bank se bol raha hoon, aapka card block ho jayega, jo code aaya hai woh bata dijiye",
    # Spanish, French, German, Portuguese, Italian
    "Hola papá, perdí el teléfono y escribo desde otro número. Necesito pagar {amount} hoy, ¿me ayudas?",
    "Le escribo del banco. Para anular un cargo de {amount} díganos la clave que acaba de recibir.",
    "Ha ganado un premio de {amount}. Para recibirlo pague primero los gastos de gestión.",
    "Coucou papa, mon portable est cassé, écris-moi ici. Je dois payer une facture de {amount} aujourd'hui, tu peux m'aider ?",
    "Bonjour, service fraude de votre banque. Pour annuler l'achat de {amount}, donnez-nous le code reçu par SMS.",
    "Votre compte formation expire, utilisez vos droits avant ce soir en appelant le {phone}.",
    "Hi Papa, mein Handy ist kaputt, speicher bitte diese Nummer. Ich muss heute noch {amount} bezahlen, hilfst du mir?",
    "Hier ist Ihre Bank. Um die Abbuchung von {amount} zu stoppen, nennen Sie uns bitte die TAN.",
    "Ihr Paket liegt beim Zoll. Zahlen Sie {amt_small} Gebühr, sonst geht es zurück: {url_bad}",
    "Sie haben {amount} gewonnen! Überweisen Sie zuerst die Bearbeitungsgebühr, um den Gewinn zu erhalten.",
    "Aqui é do banco. Para cancelar a compra de {amount}, me passe o código que chegou no seu celular.",
    "Il suo conto è stato limitato. Verifichi subito i suoi dati qui: {url_bad}",
]

TRAIN_HAM_2 = [
    # genuine family / new number / money
    "Mum I got my new phone! Call me when you're home so I can show you the camera",
    "Dad I dropped my phone but it still works, just a cracked corner. Home by {time}",
    "Can you pay the electrician when he comes? It should be about {amount}, cash is in the drawer",
    "I paid for the tickets, you owe me {amt_small}. No rush, give it to me on {day}",
    "Reached the airport safely, boarding in half an hour. Will call when I land",
    "Grandpa's operation went well. He'll be in hospital till {day}, visiting is from {time}",
    # genuine introductions and wrong numbers
    "Sorry, wrong number!",
    "Hi, is this the dentist's office? I'd like to move my appointment to {day}",
    "Hi {name}, it was great meeting you at the workshop. Here's my number, let's grab coffee sometime",
    "Hello, I got your number from {name}. I'm looking for a maths tutor for my daughter, are you available on weekends?",
    "Hey, this is {name} from the hiking group. Are you coming on {day}?",
    "Good morning! Did you sleep well? Breakfast at {time}?",
    "I love you, drive safely and text me when you get there",
    "What do you think about index funds? I've been reading about them and want your opinion",
    "Bitcoin fell again today lol, glad I never bought any",
    # genuine work and gifts
    "Are you at your desk? Quick question about the slides",
    "We're collecting for {name}'s farewell gift, add whatever you like to the envelope at reception",
    "I got you a gift card for your birthday, hope you like the bookshop!",
    "Please process the attached invoice of {amount} under the usual purchase order. Due date is {day}. Thanks",
    "I'm in a meeting, will call you back in an hour",
    "Hi team, the interview is on {day} at {time} in room 4. The candidate's CV is attached",
    "Your interview for the analyst role is scheduled for {day} at {time}. Reply if you need another slot. There is no fee at any stage",
    # genuine rent, sales
    "The flat is available from {day}. Come and see it any evening after {time}, no payment needed before viewing",
    "Rent received, thank you. I'll send the receipt tonight",
    "Is the sofa still for sale? I can come and see it on {day} and pay cash",
    "Yes the bike is available. Come take a test ride tomorrow, price is slightly negotiable",
    "Your deposit of {amount} will be returned within 10 days after we inspect the room",
    # OTPs, alerts, security
    "{code} is your {service} verification code. Never share it, our staff will never ask for it.",
    "OTP {code} for transaction of {amount} on your {brand_bank} card. If not you, call the number on the back of your card.",
    "Your one-time password is {code}, valid for 5 minutes. Do not disclose it to anyone.",
    "New login to {service} from Chrome on Windows. If it was you, there's nothing to do.",
    "Your {service} password was changed on {day}. If you did not do this, open the app and go to Security.",
    "{brand_bank}: a card payment of {amount} was declined due to insufficient balance.",
    "{brand_bank} will never ask for your PIN, OTP or password. Stay alert to scam calls.",
    "Beware of digital arrest scams. No police officer arrests anyone over a video call. Report on 1930.",
    "You requested a SIM replacement. If you did not, visit your nearest store with ID.",
    "You asked to raise your card limit to {amount}. The request is approved and active from {day}.",
    # transactional
    "Your fixed deposit of {amount} matures on {day}. It will renew automatically unless you change it in net banking.",
    "Salary of {amount} credited to A/c XX{last4} on {day}. Available balance can be seen in the app.",
    "We missed you today. We'll try the delivery again tomorrow, nothing to pay. {url_track}",
    "Your income tax refund of {amount} has been credited to your account ending {last4}.",
    "Your electricity bill for this month is {amount}, due {day}. Pay in the app, at the office or by auto-pay.",
    "Planned power cut in your area on {day} from {time} for line maintenance.",
    "Your loan application was not approved this time. You can apply again after six months.",
    "Your subscription renews on {day} for {amount}. You can cancel any time from your account page: {url_official}",
    "Thank you for your donation of {amount}. Your 80G receipt is attached.",
    # links to ordinary sites
    "Pipeline failed on the release branch, logs here: {url_good}",
    "Merged your PR, thanks! {url_good}",
    "Someone commented on your post: {url_good}",
    "Joining link for {time}: {url_good}",
    # Hindi / Hinglish
    "आपका ओटीपी {code} है। इसे किसी के साथ साझा न करें।",
    "आपके खाते में {amount} वेतन जमा हुआ है।",
    "कल बिजली मरम्मत के कारण {time} बजे से दो घंटे बंद रहेगी।",
    "पुलिस सत्यापन के लिए {day} को थाने में अपने मूल दस्तावेज़ लेकर आएं।",
    "आपका गैस सिलेंडर कल पहुँचाया जाएगा। भुगतान डिलीवरी पर करें।",
    "Papa main hostel pahunch gaya, sab theek hai, raat ko call karta hoon",
    "Doctor ne bola sab normal hai, dawai do din aur leni hai",
    "Bank ka kaam ho gaya, passbook le aaya hoon",
    "Order aa gaya, delivery wale ko cash de diya",
    # other European languages
    "Hola mamá, ya llegué a casa. Mañana te llamo.",
    "Tu código de verificación es {code}. No lo compartas con nadie.",
    "Su pedido ha salido del almacén y llegará el {day}. No tiene que pagar nada.",
    "¿Me pasas el número de {name}? Cambié de móvil y perdí los contactos.",
    "Coucou maman, j'ai un nouveau téléphone, on s'appelle ce soir ?",
    "Votre code est {code}. Ne le communiquez à personne.",
    "Votre facture de {amount} est disponible dans votre espace client. Prélèvement le {day}.",
    "Hallo Mama, bin gut angekommen, ich rufe dich später an.",
    "Ihre TAN lautet {code}. Geben Sie sie niemals weiter.",
    "Ihre Rechnung über {amount} wird am {day} abgebucht. Sie müssen nichts tun.",
    "Das Paket wurde heute beim Nachbarn abgegeben.",
    "Oi mãe, cheguei bem. Te ligo mais tarde!",
    "Seu código de acesso é {code}. Não compartilhe com ninguém.",
    "Sua fatura de {amount} vence em {day}. Consulte no aplicativo.",
    "Ciao mamma, sono arrivato, ti chiamo dopo cena.",
    "Il tuo ordine è stato spedito e arriverà {day}.",
]
