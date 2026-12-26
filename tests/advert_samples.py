"""Made-up emails in the style of common adverts, and scams dressed up as adverts. (name, sender, subject, body, link)"""

ADVERTS = [
    ("fashion sale", "Myntra <no-reply@myntra.com>", "End of Reason Sale is LIVE! 50-80% off", "Hurry! The biggest fashion sale of the year ends tonight. Shop now and get an extra 10% off with HDFC Bank credit cards. Use coupon STYLE10. Unsubscribe", "https://www.myntra.com/sale"),
    ("food offer", "Zomato <noreply@mailers.zomato.com>", "Hungry? Flat 60% OFF on your next order", "Craving biryani? Get flat 60% off up to ₹120 on your next order. Valid today only. Order now. Unsubscribe", "https://www.zomato.com/offers"),
    ("shoe shop, unknown", "Sole Studio <hello@news.solestudio.example>", "LAST CHANCE: 40% off everything", "Last chance! Our winter sale ends tonight. 40% off everything, free shipping on orders over $50. Shop now. You are receiving this email because you signed up on our website. Unsubscribe", "https://news.solestudio.example/c/123"),
    ("tracker host", "Leaf Tea <offers@leaftea.example>", "New blends, special prices", "Discover our new blends at special prices. Save 25% this week with code LEAF25. Shop now. View in browser. Unsubscribe", "https://u1234.ct.sendgrid.net/ls/click?upn=abc"),
    ("course platform", "Coursera <no-reply@m.mail.coursera.org>", "Save 50% on Coursera Plus", "Start the new year with new skills. Get 50% off your first year of Coursera Plus. Offer ends soon. Enroll now and earn a certificate from top universities. Unsubscribe", "https://www.coursera.org/plus"),
    ("coding course, unknown", "CodeCamp Pro <team@codecamppro.example>", "Become a full stack developer in 6 months", "Admissions open for our new batch! Learn web development from industry experts. Early bird discount of 30%. Limited seats, enroll now. Unsubscribe", "https://codecamppro.example/batch"),
    ("newsletter", "Morning Byte <newsletter@morningbyte.example>", "This week in tech: 7 stories you missed", "Good morning! Here is your weekly newsletter with the top stories in tech. Read more. Sponsored: get 20% off your first book. Manage preferences or unsubscribe", "https://morningbyte.example/issue/88"),
    ("job digest", "Naukri <info@naukri.com>", "12 new jobs recommended for you", "New jobs recommended for you: Python Developer, Bengaluru. Data Analyst, Pune. Apply now. Upgrade your resume with 30% off on Resume writing. Unsubscribe", "https://www.naukri.com/jobs"),
    ("travel deals", "MakeMyTrip <deals@makemytrip.com>", "Flights from ₹1,999! Republic Day sale", "Grab the lowest fares of the season. Domestic flights starting at ₹1,999. Book now, limited seats! Use code FLYNOW. Pay with your ICICI credit card for no cost EMI. Unsubscribe", "https://www.makemytrip.com/offers"),
    ("credit card advert", "HDFC Bank <offers@hdfcbank.net>", "Enjoy 5% cashback on your next shopping spree", "Get 5% cashback with your HDFC Bank credit card on Amazon and Flipkart this festive season. T&C apply. Shop now. Unsubscribe", "https://www.hdfcbank.com/offers"),
    ("app upgrade", "Spotify <no-reply@spotify.com>", "3 months of Premium for ₹0", "Try Premium free for 3 months. Ad-free music, offline listening. Limited time offer, new subscribers only. Terms apply. Unsubscribe", "https://www.spotify.com/premium"),
    ("software deal, unknown", "PixelKit <hi@pixelkit.example>", "Black Friday: lifetime deal at $49", "Our biggest deal ever! Get lifetime access to PixelKit for just $49 (was $299). Offer ends in 24 hours. Claim your discount now. Unsubscribe", "https://pixelkit.example/bf"),
    ("event invite", "DevFest <events@devfest.example>", "You're invited: free AI webinar this Saturday", "Join our free webinar on AI. Register now, seats are limited! Learn from industry experts and get a free certificate. Unsubscribe", "https://devfest.example/register"),
    ("points reminder", "Nykaa <offers@nykaa.com>", "Your reward points are expiring soon!", "Hi, your 200 reward points expire soon. Redeem them on our Pink Sale, up to 50% off on top brands. Shop now. Unsubscribe", "https://www.nykaa.com/sale"),
    ("gym, unknown", "FitHub <hello@fithub.example>", "New year, new you! Flat 30% off memberships", "Kickstart your fitness journey. Flat 30% off on annual memberships, offer valid till 31 December. Join now! Unsubscribe", "https://fithub.example/join"),
    ("hindi sale", "Meesho <offers@meesho.com>", "महा सेल: 80% तक की छूट", "महा सेल शुरू हो गई है! सभी प्रोडक्ट पर 80% तक की छूट पाएं। अभी खरीदें। ऑफर सीमित समय के लिए। Unsubscribe", "https://www.meesho.com/sale"),
    ("cart reminder", "Oak & Wool <shop@oakandwool.example>", "You left something behind", "Your cart is waiting! Complete your purchase today and get 10% off with code BACK10. Free shipping. Shop now. Unsubscribe", "https://oakandwool.example/cart"),
    ("festival offers", "Amazon.in <store-news@amazon.in>", "Great Indian Festival: deals you can't miss", "Deals of the day on mobiles, electronics and more. Up to 70% off. No cost EMI on major credit cards. Shop now. Unsubscribe", "https://www.amazon.in/deals"),
]

SCAMS = [
    ("prize", "Amazon Rewards <win@amazon-rewards.example>", "Congratulations! You won a ₹50,000 voucher", "Congratulations! You have been selected as a winner of our festive sale lucky draw. Claim your prize now, offer ends tonight. Unsubscribe", "https://amazon-rewards.example/claim"),
    ("survey gift", "Woolworths <news@woolies-gifts.example>", "Exclusive offer: free gift card", "Exclusive offer! Complete our survey and get a $500 gift card. Limited time, claim now. Unsubscribe", "https://woolies-gifts.example/s"),
    ("crypto", "BitGain <offers@bitgain.example>", "Special offer: double your bitcoin", "Limited time offer! Invest in bitcoin today and get 200% guaranteed returns. Join now. Unsubscribe", "https://bitgain.example/join"),
    ("loan", "Quick Loans <offer@quickloans.example>", "Pre-approved loan offer at 1% interest", "Special offer: instant personal loan of ₹5,00,000 pre-approved with no documents. Pay only ₹999 processing fee today. Apply now. Unsubscribe", "https://quickloans.example/apply"),
    ("task job", "HR Team <jobs@easywork.example>", "Limited offer: earn ₹5,000 daily from home", "Work from home and earn ₹5,000 daily by liking videos. Limited seats, join now on WhatsApp 98123 45670. Unsubscribe", "https://easywork.example/start"),
    ("fake brand sale", "Myntra Sale <sale@myntra-clearance.top>", "90% off clearance sale, today only", "90% off everything, today only! Shop now with coupon 90OFF. Unsubscribe", "https://myntra-clearance.top/sale"),
    ("subscription trap", "Netflix <billing@netflix-offers.example>", "Special offer: update payment to keep 50% off", "Your membership is on hold. Update your payment details today to keep your 50% discount offer. Unsubscribe", "https://netflix-offers.example/pay"),
    ("pills", "Health Store <deals@rx-cheap.example>", "Special offer: Viagra 80% off, no prescription", "Best prices on Viagra and Cialis. 80% off, no prescription needed. Buy now. Unsubscribe", "https://rx-cheap.example/buy"),
    ("gmail seller", "iPhone Deals <iphonedeals99@gmail.com>", "iPhone 17 at 70% off today only", "Best price! iPhone 17 at 70% off, today only. Limited stock. Buy now and pay by UPI in advance. Unsubscribe", "https://iphone-deals.example/buy"),
    ("short link", "Mega Store <offers@megastore.example>", "Flash sale 80% off", "Flash sale! 80% off everything today only. Shop now with coupon FLASH. Unsubscribe", "https://bit.ly/3abcde"),
    ("grant", "Energy Discount <info@energy-support.example>", "You are owed a discount", "You are eligible for a government discount on your energy bill. Limited time offer, apply now with your bank details. Unsubscribe", "https://energy-support.example/apply"),
    ("stock tips", "Trader Raj <vip@stockboom.example>", "VIP offer: 50% off stock tips", "Join now and multiply your money 10x every month with our sure-shot stock tips. 50% off today only. Unsubscribe", "https://stockboom.example/v"),
    ("work visa", "Visa Help <offer@visajobs.example>", "Limited offer: Canada work visa", "Get a Canada work visa in 7 days without IELTS. Limited seats, 30% off fees. Apply now. Unsubscribe", "https://visajobs.example/a"),
    ("antivirus", "Norton Offer <renew@norton-deal.example>", "Your PC is at risk! 80% off renewal", "Your antivirus subscription has expired and your PC may be infected. Renew now with 80% off, today only. Unsubscribe", "https://norton-deal.example/renew"),
]


def as_email(sender, subject, body, link):
    return (f"From: {sender}\r\nSubject: {subject}\r\nMIME-Version: 1.0\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
            f'<p>{body}</p><a href="{link}">View</a>')
