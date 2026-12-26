"""Training-only genuine notices, added with the real-world scam reports (data/real_reports.py).

The reports are nearly all scams, so without genuine bank, delivery and government notices in the same languages
the models would learn that any such message is a scam. Never placed in the test set.
"""

TRAIN_HAM_3 = [
    # Dutch
    "Uw pakket wordt vandaag tussen {time} en 18:00 bezorgd. Volg uw zending: {url_track}",
    "Uw bestelling {code} is verzonden. U ontvangt een bericht zodra het pakket er is.",
    "Uw verificatiecode is {code}. Deel deze code met niemand.",
    "Er is {amount} bijgeschreven op uw rekening eindigend op {last4}.",
    "Herinnering: uw factuur van {amount} wordt op {day} automatisch afgeschreven. U hoeft niets te doen.",
    "Wij vragen nooit om uw pincode of wachtwoord via sms of telefoon.",
    "Het pakket is afgeleverd bij de buren op nummer 12.",
    "Hoi, ik ben iets later vanavond, begin maar vast met eten.",
    "Kun jij morgen de kinderen ophalen van school? Ik heb een vergadering.",
    "Uw aangifte is ontvangen. U krijgt binnen drie maanden bericht per post.",
    # Italian
    "Il tuo pacco sarà consegnato oggi entro le 18:00. Segui la spedizione: {url_track}",
    "Il tuo codice di verifica è {code}. Non condividerlo con nessuno.",
    "Accredito di {amount} sul conto che termina con {last4}. Dettagli nella tua app.",
    "Pagamento di {amount} effettuato con la carta {last4}. Se non lo riconosci chiama il numero sul retro della carta.",
    "La bolletta di {amount} scade {day}. Puoi pagarla dall'app o in posta.",
    "Promemoria: visita dal dottore {day} alle {time}. Porta la tessera sanitaria.",
    "La banca non chiede mai PIN o password per telefono o messaggio.",
    "Il pacco è stato consegnato al portiere.",
    "Rimborso di {amount} disposto sulla carta usata per l'acquisto. Non serve fare nulla.",
    "Ci vediamo stasera alle otto davanti al cinema?",
    "Puoi comprare il pane quando torni? Grazie!",
    # Spanish
    "Compra de {amount} con su tarjeta terminada en {last4}. Si no la reconoce, llame al número del reverso.",
    "Su paquete se entregará hoy antes de las 20:00. Seguimiento: {url_track}",
    "Le recordamos su cita médica el {day} a las {time}. Si no puede venir, avise al centro.",
    "Hemos cargado {amount} en su cuenta por el recibo de la luz.",
    "Su banco nunca le pedirá claves por SMS ni por teléfono.",
    # French
    "Votre colis sera livré aujourd'hui avant 18h. Suivi : {url_track}",
    "Paiement de {amount} par carte se terminant par {last4}. En cas de doute, appelez le numéro au dos de la carte.",
    "Virement de {amount} reçu sur votre compte. Détails dans votre application.",
    "Votre déclaration a bien été enregistrée. Aucune autre démarche n'est nécessaire.",
    "Votre banque ne vous demandera jamais votre code par SMS.",
    # German
    "Ihr Paket wird heute zwischen 14 und 17 Uhr zugestellt. Sendung verfolgen: {url_track}",
    "Kartenzahlung über {amount} mit Karte {last4}. Bei Fragen rufen Sie die Nummer auf der Kartenrückseite an.",
    "Gutschrift über {amount} auf Ihrem Konto. Details finden Sie in der App.",
    "Erinnerung: Ihr Arzttermin ist am {day} um {time}.",
    "Wir fragen Sie niemals nach PIN oder TAN per SMS.",
    # Portuguese
    "Sua encomenda será entregue hoje até as 18h. Acompanhe: {url_track}",
    "Compra de {amount} aprovada no cartão final {last4}. Se não reconhece, ligue para o número no verso.",
    "Transferência de {amount} recebida em sua conta.",
    "Lembrete: sua consulta é {day} às {time}.",
    "O banco nunca pede sua senha por mensagem ou telefone.",
    # Hindi / Hinglish
    "आपके कार्ड से {amount} का भुगतान हुआ है। यदि आपने नहीं किया तो कार्ड के पीछे दिए नंबर पर कॉल करें।",
    "आपका पार्सल आज शाम तक पहुँच जाएगा।",
    "बैंक कभी भी फोन पर पिन या पासवर्ड नहीं पूछता।",
    "Aapki kist {amount} mil gayi hai. Dhanyavaad.",
    "Bijli ka bill {amount} hai, {day} tak office ya app se jama kar sakte hain",
    # English notices that look like the scams people report
    "Alert: purchase of {amount} on card ending {last4}. If this wasn't you, call the number on the back of your card.",
    "{courier}: your parcel arrives today between 2 and 4 pm. Track or change delivery: {url_track}",
    "{courier}: we have your parcel and will deliver it on {day}. No action is needed.",
    "Your tax return has been received. You can check progress in your online account.",
    "Your KYC documents were approved. Your account works as normal.",
    "Recharge of Rs {amt_small} successful. Your plan is valid for 28 days.",
    "You have used 50% of your daily data. Your pack resets at midnight.",
    "Your appointment at the passport office is on {day} at {time}. Bring your original documents.",
    "We are closed for the holiday on {day}. Our branches reopen the next working day.",
    "Your bill for this month is ready. Amount {amount}, due {day}. View it here: {url_official}",
    "Hi {name}, your table for four is booked for {day} at {time}. Reply C to cancel.",
    "Your prescription is ready to collect from the pharmacy until {day}.",
]
