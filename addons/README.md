# SpamFinder for Gmail and Outlook

Both add-ons call the live SpamFinder API (`https://spamfinder-jeko.onrender.com`). They read the open email only when you press **Check this email**, and send it only to SpamFinder, which doesn't store it.

For Chrome, Edge and Brave there is also a browser extension in [`../extension`](../extension/README.md).

## Gmail add-on (Google Apps Script)

Works in Gmail on the web and in the Gmail apps on Android and iOS.

1. Go to [script.google.com](https://script.google.com) and click **New project**. Name it "SpamFinder".
2. Open **Project Settings** and tick **Show "appsscript.json" manifest file in editor**.
3. Replace the contents of `appsscript.json` with [`gmail/appsscript.json`](gmail/appsscript.json), and of `Code.gs` with [`gmail/Code.gs`](gmail/Code.gs). Save.
4. Click **Deploy → Test deployments → Install**. Open Gmail, open any email, and click the SpamFinder icon in the right side panel. The first time, Google asks you to authorize the add-on.

What the add-on can access (the scopes in `appsscript.json`):

| Scope | Why |
| --- | --- |
| `gmail.addons.current.message.readonly` | Read the one email you have open, only while it's open |
| `gmail.addons.execute` | Run as a Gmail add-on |
| `script.external_request` | Send that email to SpamFinder (and only there: `urlFetchWhitelist`) |
| `script.locale` | Show the add-on in your language setting |

It can't read your other emails, send mail or change anything. To share it with others, publish it through the [Google Workspace Marketplace SDK](https://developers.google.com/workspace/marketplace/how-to-publish) from a Google Cloud project; a public listing goes through Google's review.

## Outlook add-in

Works in Outlook on the web, the new Outlook for Windows, classic Outlook (Windows and Mac) and Outlook mobile. The add-in's panel is a page on the SpamFinder site, [`/outlook/taskpane.html`](../web/outlook/taskpane.html), so the server must be deployed with the `web/outlook` folder (it is, by default).

1. Open [aka.ms/olksideload](https://aka.ms/olksideload). It opens **Add-ins for Outlook**.
2. Choose **My add-ins → Custom add-ins → Add a custom add-in → Add from file** and pick [`outlook/manifest.xml`](outlook/manifest.xml).
3. Open an email. Click **Check for scam** in the toolbar (in Outlook on the web it's under the **Apps** button or the **…** menu), then **Check this email**.

The add-in asks only for `ReadItem`: it can read the email you have open, and nothing else. Links wrapped by Microsoft Safe Links are unwrapped so SpamFinder checks where they really go. To publish it for everyone, submit the manifest through [Microsoft Partner Center](https://learn.microsoft.com/office/dev/add-ins/publish/publish-office-add-ins-to-appsource); an organization admin can also deploy it to all users from the Microsoft 365 admin center.

If you deploy SpamFinder at a different address, replace `https://spamfinder-jeko.onrender.com` in `outlook/manifest.xml`, `gmail/appsscript.json` and `gmail/Code.gs`.
