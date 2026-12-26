# SpamFinder browser extension

Check whether a message is a scam without leaving the page. Works in Chrome, Edge and Brave (Manifest V3, no build step).

- **Popup:** click the toolbar icon, paste a message, press **Check message** (or Ctrl+Enter).
- **Right-click:** select text on any page, right-click, choose **Check with SpamFinder**.
- **Gmail and Outlook on the web:** open an email and click **Check this email** (bottom right). SpamFinder also checks the sender, any link whose text doesn't match where it really goes and, in Gmail, the names of attachments. For genuine notices from well-known companies it shows why they look safe.
- **Also check links online** (off by default): looks the links up in live phishing lists on the SpamFinder server.

## Load it (no store needed)

1. Open `chrome://extensions` (Edge: `edge://extensions`, Brave: `brave://extensions`).
2. Turn on **Developer mode**.
3. Click **Load unpacked** and pick this `extension` folder.

**After an update:** click the reload icon on the SpamFinder card in `chrome://extensions`, then refresh Gmail or Outlook.

The first check after the server has been idle can take up to a minute while it wakes up.

## Privacy

| Data | When | Where it goes | Kept? |
| --- | --- | --- | --- |
| The message or email you check (text, sender, subject, links, and attachment names in Gmail) | Only when you click Check | `spamfinder-jeko.onrender.com` over HTTPS | No, the server doesn't store checked messages |
| Selected text from the right-click menu | When you choose the menu item | In memory (`storage.session`) until the result window opens, then deleted | No |
| The "Also check links online" setting | When you change it | Your browser (`storage.sync`) | Until you change it |

The extension never reads a page or an email on its own, has no analytics, and loads no remote code.
In Gmail and Outlook, images, scripts and styling are removed before sending; only text, link addresses and attachment names go, never the files themselves.

## Permissions

| Permission | Why |
| --- | --- |
| `contextMenus` | The **Check with SpamFinder** right-click item |
| `storage` | Remembers the online-check setting; holds the right-click selection briefly |
| `https://spamfinder-jeko.onrender.com/*` | The SpamFinder API that does the check |
| Content script on `mail.google.com`, `outlook.live.com`, `outlook.office.com`, `outlook.office365.com` | Shows the **Check this email** button |

## Publishing (your accounts)

`artifacts/spamfinder-extension-1.1.3.zip` is created by the builder's `package` command (not committed).
Upload it in the [Chrome Web Store developer dashboard](https://chrome.google.com/webstore/devconsole) (one-time $5 fee) or [Edge Add-ons](https://partner.microsoft.com/dashboard/microsoftedge). Use the description and permission reasons above, and declare "website content" and "personal communications" as data handled, sent only to provide the feature, not sold or shared.

Gmail and Outlook change their page layout from time to time. If the button can't find the open email, select the email text and use the right-click menu instead.
