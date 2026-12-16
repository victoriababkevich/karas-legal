// Wysyłka formularzy strony (Kontakt i kalkulator słupów) przez Microsoft 365 (Microsoft Graph).
//
// Zmienne środowiskowe (ustawiane WYŁĄCZNIE w panelu Vercel, nigdy w kodzie):
//   M365_TENANT_ID, M365_CLIENT_ID  – dane aplikacji z Microsoft Entra ID
//   Logowanie do Microsoft BEZ hasła (zalecane): federacja OIDC Vercel → Entra (federated credential).
//     Funkcja przekazuje Microsoftowi krótkotrwały token Vercela (nagłówek x-vercel-oidc-token).
//     W Entra: Issuer https://oidc.vercel.com/<team-slug>,
//              Subject owner:<team-slug>:project:<nazwa-projektu>:environment:production,
//              Audience https://vercel.com/<team-slug>
//   M365_CLIENT_SECRET – tylko awaryjnie, gdyby federacji nie dało się użyć (wtedy ma pierwszeństwo).
//   FORM_SENDER     – skrzynka nadawcza, np. formularz@karas-chacia.com
//   FORM_RECIPIENT  – adres, na który trafiają zgłoszenia (kancelaria@karas-chacia.com)
//
// Zasady: treść zgłoszeń NIE trafia do logów; „Wysłano” tylko po faktycznej wysyłce;
// osoba pisząca dostaje krótkie potwierdzenie bez treści zgłoszenia (decyzja kancelarii).

const LIMITY = { imie: 120, firma: 160, email: 160, telefon: 40, kategoria: 120, opis: 5000, dzialka: 80, wynik: 400 };
const EMAIL_RE = /^[^\s@<>"']+@[^\s@<>"']+\.[^\s@<>"']{2,}$/;
const MIN_CZAS_MS = 3000;            // szybciej niż 3 s po otwarciu strony = automat
const OKNO_MS = 10 * 60 * 1000;      // limit wysyłek z jednego adresu IP
const MAX_W_OKNIE = 5;
const wysylki = new Map();           // pamięć jednej instancji funkcji – podstawowa ochrona
let token = null, tokenWaznyDo = 0;

function dozwolonyOrigin(origin) {
  if (!origin) return false;
  try {
    const h = new URL(origin).hostname;
    return h === 'www.karas-chacia.com' || h === 'karas-chacia.com' ||
           h === 'karas-legal.vercel.app' || /^karas-legal-[a-z0-9-]+\.vercel\.app$/.test(h) ||
           h === 'localhost';
  } catch { return false; }
}

function tekst(v, max) {
  return String(v ?? '').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '').trim().slice(0, max);
}
function bezNowychLinii(v) { return v.replace(/[\r\n]+/g, ' '); }
function html(v) {
  return v.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/\n/g, '<br>');
}

function przekroczonyLimit(ip) {
  const teraz = Date.now();
  const lista = (wysylki.get(ip) || []).filter(t => teraz - t < OKNO_MS);
  if (lista.length >= MAX_W_OKNIE) { wysylki.set(ip, lista); return true; }
  lista.push(teraz); wysylki.set(ip, lista);
  if (wysylki.size > 5000) wysylki.clear();
  return false;
}

async function pobierzToken(oidc) {
  if (token && Date.now() < tokenWaznyDo - 60000) return token;
  const uwierzytelnienie = process.env.M365_CLIENT_SECRET
    ? { client_secret: process.env.M365_CLIENT_SECRET }
    : { client_assertion_type: 'urn:ietf:params:oauth:client-assertion-type:jwt-bearer', client_assertion: oidc || '' };
  const r = await fetch(`https://login.microsoftonline.com/${encodeURIComponent(process.env.M365_TENANT_ID)}/oauth2/v2.0/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      client_id: process.env.M365_CLIENT_ID,
      ...uwierzytelnienie,
      scope: 'https://graph.microsoft.com/.default',
      grant_type: 'client_credentials',
    }),
  });
  if (!r.ok) {
    const j = await r.json().catch(() => ({}));
    // tylko kod błędu Microsoft (AADSTS…), bez danych z formularza
    throw new Error(`token ${r.status} ${j.error || ''} ${(j.error_description || '').split(/\r?\n/)[0].slice(0, 300)}`);
  }
  const j = await r.json();
  token = j.access_token; tokenWaznyDo = Date.now() + (j.expires_in || 3600) * 1000;
  return token;
}

async function wyslij({ temat, trescHtml, do: odbiorca, odpowiedzDo, oidc }) {
  const t = await pobierzToken(oidc);
  const message = {
    subject: temat,
    body: { contentType: 'HTML', content: trescHtml },
    toRecipients: [{ emailAddress: { address: odbiorca } }],
  };
  if (odpowiedzDo) message.replyTo = [{ emailAddress: { address: odpowiedzDo } }];
  const r = await fetch(`https://graph.microsoft.com/v1.0/users/${encodeURIComponent(process.env.FORM_SENDER)}/sendMail`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${t}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, saveToSentItems: false }),
  });
  if (r.status !== 202) {
    const j = await r.json().catch(() => ({}));
    throw new Error(`sendMail ${r.status} ${j.error?.code || ''} ${(j.error?.message || '').slice(0, 300)}`);
  }
}

function wiersze(pary) {
  return '<table cellpadding="6" style="border-collapse:collapse;font-family:Arial,sans-serif;font-size:14px">' +
    pary.filter(([, v]) => v).map(([k, v]) =>
      `<tr><td style="color:#555;vertical-align:top;white-space:nowrap"><b>${html(k)}</b></td><td>${html(v)}</td></tr>`).join('') +
    '</table>';
}

const POTWIERDZENIE =
  '<div style="font-family:Arial,sans-serif;font-size:14px;line-height:1.6;color:#091C2E">' +
  '<p>Dzień dobry,</p><p>dziękujemy za&nbsp;kontakt. Otrzymaliśmy Twoje zgłoszenie i&nbsp;odezwiemy się w&nbsp;ciągu 1&nbsp;dnia roboczego.</p>' +
  '<p>Karaś Chacia i&nbsp;Wspólnicy sp.&nbsp;k.<br>al. Jerozolimskie 181A, 02-222 Warszawa<br>tel. 22 299 31 18 · ' +
  '<a href="https://www.karas-chacia.com">www.karas-chacia.com</a></p>' +
  '<p style="color:#888;font-size:12px">Wiadomość wysłana automatycznie. Jeśli to nie Ty wypełniałeś formularz, zignoruj ją.</p></div>';

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return res.status(405).json({ ok: false }); }
  if (!dozwolonyOrigin(req.headers.origin)) return res.status(403).json({ ok: false });

  const wymagane = ['M365_TENANT_ID', 'M365_CLIENT_ID', 'FORM_SENDER', 'FORM_RECIPIENT'];
  const oidc = req.headers['x-vercel-oidc-token'];
  if (wymagane.some(k => !process.env[k]) || (!process.env.M365_CLIENT_SECRET && !oidc)) {
    console.error('formularz: brak konfiguracji');
    return res.status(503).json({ ok: false });
  }

  const b = (req.body && typeof req.body === 'object') ? req.body : {};
  // pułapki na boty: ukryte pole wypełnione albo wysyłka zbyt szybka → udajemy sukces, nic nie wysyłamy
  if (tekst(b.www, 200) || (Number(b.t) > 0 && Number(b.t) < MIN_CZAS_MS)) return res.status(200).json({ ok: true });

  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'brak';
  if (przekroczonyLimit(ip)) return res.status(429).json({ ok: false, powod: 'limit' });

  const typ = b.typ === 'slupy' ? 'slupy' : b.typ === 'kontakt' ? 'kontakt' : null;
  if (!typ) return res.status(400).json({ ok: false });

  const d = {};
  for (const k of Object.keys(LIMITY)) d[k] = tekst(b[k], LIMITY[k]);
  for (const k of ['imie', 'firma', 'email', 'telefon', 'kategoria', 'dzialka', 'wynik']) d[k] = bezNowychLinii(d[k]);
  const emailOk = EMAIL_RE.test(d.email);
  if (d.email && !emailOk) return res.status(400).json({ ok: false, powod: 'email' });

  let temat, tresc;
  if (typ === 'kontakt') {
    if (!d.imie || !emailOk || !d.opis) return res.status(400).json({ ok: false, powod: 'pola' });
    temat = `Formularz kontaktowy: ${d.imie}${d.kategoria ? ' – ' + d.kategoria : ''}`;
    tresc = '<p style="font-family:Arial,sans-serif">Nowe zgłoszenie z&nbsp;formularza <b>Kontakt</b> na&nbsp;stronie www.</p>' +
      wiersze([['Imię i nazwisko', d.imie], ['Firma', d.firma], ['E-mail', d.email], ['Telefon', d.telefon],
               ['Kategoria', d.kategoria], ['Opis sprawy', d.opis]]);
  } else {
    if (!d.imie || (!d.telefon && !emailOk)) return res.status(400).json({ ok: false, powod: 'pola' });
    temat = `Kalkulator słupów: ${d.imie}${d.dzialka ? ' – działka ' + d.dzialka : ''}`;
    tresc = '<p style="font-family:Arial,sans-serif">Nowe zgłoszenie z&nbsp;<b>kalkulatora słupów energetycznych</b>.</p>' +
      wiersze([['Imię i nazwisko', d.imie], ['Telefon', d.telefon], ['E-mail', d.email], ['Numer działki', d.dzialka],
               ['Wynik kalkulatora', d.wynik]]);
  }
  temat = temat.slice(0, 200);
  tresc += '<p style="font-family:Arial,sans-serif;color:#888;font-size:12px">„Odpowiedz” w&nbsp;programie pocztowym odpisze bezpośrednio osobie, która wysłała formularz' +
    (emailOk ? '' : ' – <b>ta osoba nie podała e-maila, kontakt telefoniczny</b>') + '.</p>';

  try {
    await wyslij({ temat, trescHtml: tresc, do: process.env.FORM_RECIPIENT, odpowiedzDo: emailOk ? d.email : null, oidc });
  } catch (e) {
    console.error('formularz: wysyłka nieudana', e.message);   // tylko kod błędu, bez danych z formularza
    return res.status(502).json({ ok: false });
  }
  if (emailOk) {
    try {
      await wyslij({ temat: 'Otrzymaliśmy Twoje zgłoszenie – Karaś Chacia i Wspólnicy', trescHtml: POTWIERDZENIE, do: d.email, odpowiedzDo: process.env.FORM_RECIPIENT, oidc });
    } catch (e) {
      console.error('formularz: potwierdzenie nieudane', e.message);  // zgłoszenie już doszło – nie zgłaszamy błędu osobie
    }
  }
  return res.status(200).json({ ok: true });
};
