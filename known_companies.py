"""Well-known companies and the domains only they control. Used to recognise their genuine emails (sender_trust.py).

Kept apart from BRANDS in scam_signals.py: those names are also searched for in messages, and names such as "Claude"
or "Target" are ordinary words. Left out on purpose:
* services whose emails carry text written by strangers (Slack, Zoom, Stripe, Booking.com, Discord, Canva, ...)
* domains where anyone can publish a page (github.io, vercel.app, onrender.com, ...)
"""

from __future__ import annotations

KNOWN_COMPANIES: dict[str, tuple[str, ...]] = {
    # software and AI
    "Anthropic": ("anthropic.com", "claude.ai", "claude.com"), "OpenAI": ("openai.com", "chatgpt.com"),
    "GitHub": ("github.com",), "Render": ("render.com",), "Vercel": ("vercel.com",), "Netlify": ("netlify.com",),
    "Cloudflare": ("cloudflare.com",), "DigitalOcean": ("digitalocean.com",), "MongoDB": ("mongodb.com",),
    "Supabase": ("supabase.com",), "Namecheap": ("namecheap.com",), "GoDaddy": ("godaddy.com",),
    "Hostinger": ("hostinger.com",), "Mozilla": ("mozilla.org", "firefox.com"), "NVIDIA": ("nvidia.com",),
    "Samsung": ("samsung.com",), "Dell": ("dell.com",), "HP": ("hp.com",), "Lenovo": ("lenovo.com",),
    "Grammarly": ("grammarly.com",), "Bitwarden": ("bitwarden.com",), "LastPass": ("lastpass.com",),
    "ElevenLabs": ("elevenlabs.io",), "Duolingo": ("duolingo.com",), "Coursera": ("coursera.org",),
    "Udemy": ("udemy.com", "udemymail.com"),
    # games and video
    "PlayStation": ("playstation.com", "sony.com"), "Nintendo": ("nintendo.com",), "Epic Games": ("epicgames.com",),
    "EA": ("ea.com",), "Riot Games": ("riotgames.com",), "Disney+": ("disneyplus.com",),
    "JioHotstar": ("hotstar.com", "jiohotstar.com"),
    # India: shopping, travel, telecom, money
    "Swiggy": ("swiggy.in", "swiggy.com"), "Zomato": ("zomato.com",), "BigBasket": ("bigbasket.com",),
    "Blinkit": ("blinkit.com",), "Myntra": ("myntra.com",), "Meesho": ("meesho.com",), "Nykaa": ("nykaa.com",),
    "AJIO": ("ajio.com",), "Jio": ("jio.com",), "Airtel": ("airtel.in", "airtel.com"), "Vi": ("myvi.in",),
    "IRCTC": ("irctc.co.in",), "MakeMyTrip": ("makemytrip.com",), "IndiGo": ("goindigo.in",), "Ola": ("olacabs.com",),
    "NPCI": ("npci.org.in",), "LIC": ("licindia.in",), "CRED": ("cred.club",), "Groww": ("groww.in",),
    "Zerodha": ("zerodha.com",), "Upstox": ("upstox.com",), "Punjab National Bank": ("pnbindia.in",),
    "Bank of Baroda": ("bankofbaroda.in", "bankofbaroda.com"), "Canara Bank": ("canarabank.com",),
    "Union Bank of India": ("unionbankofindia.co.in",), "IndusInd Bank": ("indusind.com",),
    "Yes Bank": ("yesbank.in",), "IDFC FIRST Bank": ("idfcfirstbank.com",), "Federal Bank": ("federalbank.co.in",),
    # elsewhere: money, shopping, travel
    "American Express": ("americanexpress.com", "aexp.com"), "Visa": ("visa.com",), "Mastercard": ("mastercard.com",),
    "Capital One": ("capitalone.com",), "Revolut": ("revolut.com",), "Monzo": ("monzo.com",),
    "NatWest": ("natwest.com",), "Lloyds Bank": ("lloydsbank.co.uk", "lloydsbank.com"),
    "Santander": ("santander.co.uk", "santander.com"), "Walmart": ("walmart.com",), "Target": ("target.com",),
    "IKEA": ("ikea.com",), "Uber": ("uber.com",), "Expedia": ("expedia.com",),
}


def known_company(host: str) -> str | None:
    host = (host or "").lower().rstrip(".")
    for name, domains in KNOWN_COMPANIES.items():
        if any(host == d or host.endswith("." + d) for d in domains):
            return name
    return None
