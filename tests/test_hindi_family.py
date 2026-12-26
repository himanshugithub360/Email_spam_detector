"""Rules for 'Hi Mum / Hi Dad' scams in every supported language, and for Hindi and Hinglish scams."""

import pytest

from scam_signals import detect_language, text_signals


def ids(text):
    return {s.id for s in text_signals(text, [])}


@pytest.mark.parametrize("text", [
    "Hi mum, my phone is broken, this is my new number. Message me on WhatsApp",
    "Hallo Papa, mein Handy ist kaputt. Das ist meine neue Nummer, schreib mir auf WhatsApp",
    "Hola mamá, perdí el móvil. Este es mi nuevo número, escríbeme por WhatsApp",
    "Hoi mam, mijn telefoon is kapot, dit is mijn nieuwe nummer. Stuur me een bericht",
    "Ciao mamma, ho perso il cellulare, questo è il nuovo numero, scrivimi su WhatsApp",
    "Coucou maman, mon téléphone est cassé, voici mon nouveau numéro, écris-moi",
    "Mãe, meu celular quebrou, esse é meu novo número, me chama no WhatsApp",
    "मम्मी मेरा फोन टूट गया है, यह नया नंबर है, पैसे भेज दो",
    "Papa mera phone kho gaya, naya number hai ye, paise bhej do",
])
def test_family_script_is_found(text):
    assert "family_script" in ids(text)


@pytest.mark.parametrize("text", [
    "Hallo Mama, bin gut angekommen, ich rufe dich später an.",
    "Mamá, he llegado bien. Mañana te llamo.",
    "Papa kannst du mich um 5 abholen?",
    "मम्मी आज देर हो जाएगी, आप लोग खाना खा लेना।",
    "Hi all, this is Tom, I changed my number. See you Friday",
    "Mum please send me your lasagne recipe",
])
def test_ordinary_family_messages_are_not(text):
    assert "family_script" not in ids(text)


@pytest.mark.parametrize("text,expected", [
    ("आपका बिजली कनेक्शन आज रात काट दिया जाएगा", "threat"),
    ("जो कोड आपके फोन पर आया है वह कोड बताइए", "credentials"),
    ("बधाई हो! आप लकी ड्रा के विजेता हैं", "prize"),
    ("पार्ट टाइम जॉब, रोज़ 5000 कमाएं", "too_good"),
    ("Aapka SIM band ho jayega, OTP bataiye", "credentials"),
])
def test_hindi_scam_phrases(text, expected):
    assert expected in ids(text)


@pytest.mark.parametrize("text", [
    "आपका OTP 482913 है। इसे किसी के साथ साझा न करें।",
    "अपना पिन, ओटीपी या कार्ड नंबर किसी को न बताएं।",
    "Bijli ka bill jama kar diya hai, receipt rakh lena",
    "मम्मी मैं घर आ रहा हूँ",
])
def test_genuine_hindi_does_not_ask_for_codes_or_threaten(text):
    assert not ids(text) & {"credentials", "threat", "too_good", "prize"}


def test_dutch_and_italian_are_recognised():
    assert detect_language("Dit is mijn nieuwe nummer, stuur je een bericht naar mij")["code"] == "nl"
    assert detect_language("Il suo pacco è in attesa, questo è il conto per la consegna")["code"] == "it"
