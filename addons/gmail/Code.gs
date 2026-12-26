/**
 * SpamFinder for Gmail: a side-panel card that checks the email you have open.
 * Nothing is checked until you press "Check this email". Only that email is read,
 * and it is sent only to the SpamFinder API.
 */

var API = 'https://spamfinder-jeko.onrender.com';
var SITE = API + '/app/';
var PROPS = PropertiesService.getUserProperties();

var LEVEL_COLOR = { danger: '#FF6159', spam: '#FF6159', caution: '#F5B14C', safe: '#3ECF8E' };

function onHomepage() {
  return CardService.newCardBuilder()
    .setHeader(header_('Is this a scam?'))
    .addSection(CardService.newCardSection()
      .addWidget(CardService.newTextParagraph().setText(
        'Open an email and SpamFinder will offer to check it: the words, the sender and every link.'))
      .addWidget(onlineSwitch_()))
    .build();
}

function onGmailMessage(e) {
  var section = CardService.newCardSection()
    .addWidget(CardService.newTextParagraph().setText(
      'Check this email for scam signs. It is sent only to SpamFinder and is not stored.'))
    .addWidget(onlineSwitch_())
    .addWidget(CardService.newTextButton()
      .setText('Check this email')
      .setTextButtonStyle(CardService.TextButtonStyle.FILLED)
      .setBackgroundColor('#FF6A1F')
      .setOnClickAction(CardService.newAction()
        .setFunctionName('checkMessage')
        .setParameters({ messageId: e.gmail.messageId })));
  return CardService.newCardBuilder().setHeader(header_('SpamFinder')).addSection(section).build();
}

function toggleOnline(e) {
  var on = e.formInput && e.formInput.online_check === 'on';
  PROPS.setProperty('onlineCheck', on ? 'on' : 'off');
  return CardService.newActionResponseBuilder()
    .setNotification(CardService.newNotification().setText(on ? 'Links will also be checked online.' : 'Online link check is off.'))
    .build();
}

function checkMessage(e) {
  var accessToken = e.gmail.accessToken;
  GmailApp.setCurrentMessageAccessToken(accessToken);
  var msg = GmailApp.getMessageById(e.parameters.messageId);
  var raw = [
    'From: ' + clean_(msg.getFrom()),
    'Subject: ' + clean_(msg.getSubject() || '(no subject)'),
    'MIME-Version: 1.0',
    'Content-Type: text/html; charset=utf-8',
    '',
    simplify_(msg.getBody())
  ].join('\r\n');

  var report;
  try {
    var res = UrlFetchApp.fetch(API + '/api/analyze', {
      method: 'post',
      contentType: 'application/json',
      payload: JSON.stringify({ text: raw, threshold: 0.5, online_check: PROPS.getProperty('onlineCheck') === 'on' }),
      muteHttpExceptions: true
    });
    if (res.getResponseCode() !== 200) throw new Error('HTTP ' + res.getResponseCode());
    report = JSON.parse(res.getContentText());
  } catch (err) {
    return navigate_(errorCard_('Couldn\'t reach SpamFinder. The server may be waking up, so try again in a minute.'));
  }
  return navigate_(resultCard_(report));
}

// ---------------------------------------------------------------- cards

function resultCard_(r) {
  var color = (r.promotion ? LEVEL_COLOR.caution : LEVEL_COLOR[r.level]) || '#A1A1AA';
  var risk = Math.round((r.risk_score || 0) * 100);
  var card = CardService.newCardBuilder().setHeader(header_('SpamFinder result'));

  var top = CardService.newCardSection()
    .addWidget(CardService.newDecoratedText()
      .setTopLabel('Verdict')
      .setText('<font color="' + color + '"><b>' + esc_(r.level_label || r.level) + '</b></font>')
      .setBottomLabel(risk + '% risk'));
  if (r.scam_type && r.scam_type.label) {
    top.addWidget(CardService.newDecoratedText().setTopLabel('Looks like').setText(esc_(r.scam_type.label))
      .setBottomLabel(esc_(r.scam_type.about || '')).setWrapText(true));
  }
  card.addSection(top);

  if (r.advice && r.advice.summary) {
    var steps = (r.advice.steps || []).slice(0, 4).map(function (s, i) { return (i + 1) + '. ' + esc_(s); });
    card.addSection(CardService.newCardSection().setHeader('What to do')
      .addWidget(CardService.newTextParagraph().setText('<b>' + esc_(r.advice.summary) + '</b>' + (steps.length ? '<br>' + steps.join('<br>') : ''))));
  }

  var flags = (r.signals || []).filter(function (s) { return s.weight > 0; }).slice(0, 5);
  if (flags.length) {
    var fs = CardService.newCardSection().setHeader('Why we think so');
    flags.forEach(function (s) {
      var dot = s.severity === 'high' ? '#FF6159' : s.severity === 'medium' ? '#F5B14C' : '#A1A1AA';
      fs.addWidget(CardService.newDecoratedText().setText('<font color="' + dot + '">●</font> ' + esc_(s.title))
        .setBottomLabel(esc_(s.detail || '')).setWrapText(true));
    });
    card.addSection(fs);
  }

  var links = (r.links || []).slice(0, 5);
  if (links.length) {
    var ls = CardService.newCardSection().setHeader('Links (made safe to copy)');
    var label = { danger: 'Dangerous', caution: 'Suspicious', safe: 'Looks OK' };
    links.forEach(function (l) {
      var listed = l.reputation && l.reputation.listed;
      ls.addWidget(CardService.newDecoratedText().setText(esc_(l.display || ''))
        .setTopLabel(listed ? 'On a phishing list' : (label[l.level] || '')).setWrapText(true));
    });
    card.addSection(ls);
  }

  card.addSection(CardService.newCardSection()
    .addWidget(CardService.newTextParagraph().setText('<font color="#888888">A second opinion, not a guarantee.</font>'))
    .addWidget(CardService.newTextButton().setText('Open the full scanner')
      .setOpenLink(CardService.newOpenLink().setUrl(SITE))));
  return card.build();
}

function errorCard_(text) {
  return CardService.newCardBuilder().setHeader(header_('SpamFinder'))
    .addSection(CardService.newCardSection().addWidget(CardService.newTextParagraph().setText(esc_(text))))
    .build();
}

function onlineSwitch_() {
  return CardService.newDecoratedText()
    .setText('Also check links online')
    .setBottomLabel('Looks the links up in live phishing lists on the SpamFinder server.')
    .setWrapText(true)
    .setSwitchControl(CardService.newSwitch()
      .setFieldName('online_check')
      .setValue('on')
      .setSelected(PROPS.getProperty('onlineCheck') === 'on')
      .setOnChangeAction(CardService.newAction().setFunctionName('toggleOnline')));
}

function header_(title) {
  return CardService.newCardHeader().setTitle(title)
    .setImageUrl('https://spamfinder-jeko.onrender.com/app/icon-128.png').setImageStyle(CardService.ImageStyle.SQUARE);
}

function navigate_(card) {
  return CardService.newActionResponseBuilder().setNavigation(CardService.newNavigation().pushCard(card)).build();
}

// ---------------------------------------------------------------- helpers

function clean_(s) { return String(s || '').replace(/[\r\n]+/g, ' ').trim(); }

// Card text allows a little HTML; escape everything that came from the server.
function esc_(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// Keep only text and links from the email HTML (no images, styles or scripts), capped in size.
function simplify_(html) {
  return String(html || '')
    .replace(/<(script|style|head)[\s\S]*?<\/\1>/gi, '')
    .replace(/<img[^>]*>/gi, '')
    .replace(/<(?!\/?a[\s>]|br\s*\/?>)[^>]+>/gi, ' ')
    .replace(/\s{2,}/g, ' ')
    .slice(0, 150000);
}
