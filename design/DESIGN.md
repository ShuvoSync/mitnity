# Mitnity design rules

Every page follows this file. The owner chose this look ("Glass tickets") on 1 January 2027.
Dark is the main theme; light must work too.

For the AI: read this file before you write any page. Use the classes in `components.css`
and the values in `tokens.css`. Do not write a colour, size or space as a number when a value
exists. If a page needs something that is not here, build it from these values, add it to
`components.css`, `guide.html` and this file, and tell the owner.

| File | What it is |
|---|---|
| `DESIGN.md` | The rules (this file) |
| `guide.html` | The same rules as pictures. Open it in a browser |
| `home.html` | A finished example page |
| `tokens.css` | All colours, spaces, corners, shadows |
| `components.css` | All parts. Class names start with `m-` |
| `behaviour.js` | Theme button, and the search bar that moves to the top |
| `pictures/`, `icons/`, `fonts/` | 3D objects, line icons, the Outfit font |

The website uses these files directly: `frontend/scripts/copy-design.mjs` copies them before every start
and build. Change them only here. The React component of each part is in `frontend/src/parts/`.
The website does not use `behaviour.js`: `ThemeButton.tsx` and `Home.tsx` do the same there.

## The look in five lines

1. Dark purple page with three soft lights behind it. The lights stay weak.
2. Events and event types look like **tickets** with cut corners and a dashed tear line.
3. Everything else is a **glass card**: see-through, blurred, 1px edge, 28px corners.
4. **One action colour** (`main`). Other colours only mean an event type or a message.
5. Plenty of space. When in doubt, use the bigger space.

## Space

Only these: 4, 8, 12, 16, 20, 24, 32, 48, 64. Names: `--space-4` to `--space-64`.

| Space | Use |
|---|---|
| 4 | Title to the small line under it. |
| 8 | Icon to its text. Between lines in one group. |
| 12 | Between small buttons. Between parts of a phone card. |
| 16 | Between cards on phones. Padding of cards on phones. |
| 20 | Left and right side of the page on phones. |
| 24 | Between cards on web. Padding of cards on web. Side of the page on web. |
| 32 | Between the calendar title and the days. Padding of a dialog on web. |
| 48 | Between two sections of a page. |
| 64 | Below the search bar on the home page. End of the page. |

| Where | Web | Phone (640px and smaller) |
|---|---|---|
| Side of the page | 24 | 20 |
| Widest content | 1120 (forms 480) | full width |
| Card padding | 24 | 16 |
| Between cards | 24 | 16 |
| Between sections | 48 | 48 |
| Section title to its content | 24 | 16 |
| Between parts inside a card | 16 | 16 |
| Between form fields | 24 | 16 |
| Field name, field, help text | 8 | 8 |
| Icon to its words | 8 | 8 |
| Title to the small line under it | 4 | 4 |
| Top bar height | 76 | 72 |
| Event ticket: picture, text padding, stub | 176, 20 top and 24 sides, 136 | 104, 16 top and 12 sides, 96 |
| Event type ticket: picture, tear line | 212, at 248 | 156, at 188 |

Use `gap` between things, not margins on each thing.

## Corners and depth

| Name | Size | Use |
|---|---|---|
| `--radius-sm` | 12px | Labels, small boxes. |
| `--radius-md` | 20px | Form fields, calendar days, pictures inside a card. |
| `--radius-lg` | 28px | Every card, ticket, dialog. |
| `--radius-full` | 999px | Buttons, search bar, round buttons, bottom menu. |

Glass = `--glass` + 1px `--edge` + 22px blur + `--lift` shadow. Never glass on glass. Menus and
dialogs are solid (`--solid`, `--float`). For old phones add `m-simple` to the page: no blur.

## Text

Font: Outfit (`--font-main`). Class: `m-` and the name; for `card` it is `m-card-title`; `body` is the default.

| Name | Web | Phone | Line height | Weight | Letter space | Use |
|---|---|---|---|---|---|---|
| display | 76 | 44 | 1.02 | 700 | -0.035em | Home page headline only. |
| title | 48 | 36 | 1.05 | 700 | -0.03em | Name of a page or an event. One per page. |
| heading | 36 | 28 | 1.15 | 700 | -0.02em | Title of a section. |
| card-big | 28 | 24 | 1.15 | 700 | -0.02em | Title of an event type card, a dialog, a big card. |
| card | 24 | 20 | 1.15 | 600 | -0.015em | Title of an event ticket or a normal card. |
| lead | 20 | 18 | 1.45 | 400 | 0 | The sentence under a headline. |
| body | 16 | 16 | 1.5 | 400 | 0 | Everything else. Use weight 600 for buttons, prices and names. |
| small | 14 | 14 | 1.45 | 400 | 0 | Second-level details. Never smaller than this. |

Words: short, simple English. Sentence case. Buttons say what happens.

## Colours

Use the name: `var(--main)`.

| Name | Dark | Light | Use |
|---|---|---|---|
| `bg` | #0e0a1d | #f8f5ff | Page background. |
| `glow-1` | #541a50 | #fde2f0 | Soft pink light behind the page. Only inside .m-page, never on a card. |
| `glow-2` | #25307e | #dde5ff | Soft blue light behind the page. |
| `glow-3` | #0d4048 | #def4f2 | Soft green light behind the page. |
| `text` | #f7f4ff | #211a3d | Titles and normal text. |
| `dim` | #dad5ec | #544d6e | Second-level text: time, place, help text. |
| `main` | #e0cdff | #6a2fd6 | The one action colour: main buttons, prices, links, the chosen day. |
| `on-main` | #2c0f63 | #ffffff | Text and icons on main. |
| `glass` | rgba(255,255,255,0.075) | rgba(255,255,255,0.62) | Background of every normal card, with blur. |
| `edge` | rgba(255,255,255,0.16) | rgba(255,255,255,0.95) | 1px border of glass, and the ticket tear line. |
| `soft` | rgba(255,255,255,0.11) | rgba(255,255,255,0.78) | A quiet box inside a card: a day, a round button, a form field. |
| `line` | rgba(255,255,255,0.14) | rgba(33,26,61,0.13) | Line between rows inside a card. |
| `control` | #b8b1d4 | #857d9f | Border of form fields, so people can see where to type. |
| `solid` | #1d1733 | #ffffff | Solid card for menus and dialogs, and when blur is not available. |
| `bar` | rgba(20,14,40,0.78) | rgba(250,247,255,0.82) | Top bar after scrolling. |
| `nav` | #221a3e | #ffffff | Bottom menu on phones. |
| `scrim` | rgba(5,3,14,0.66) | rgba(33,26,61,0.42) | Behind an open dialog. |
| `tint-music` | rgba(126,92,255,0.46) | rgba(168,142,255,0.50) | Music card or picture background. |
| `tint-food` | rgba(255,132,44,0.42) | rgba(255,170,98,0.52) | Food card or picture background. |
| `tint-sports` | rgba(46,134,255,0.44) | rgba(120,176,255,0.52) | Sports card or picture background. |
| `tint-family` | rgba(24,190,130,0.38) | rgba(98,218,172,0.48) | Family card or picture background. |
| `tint-arts` | rgba(255,84,132,0.38) | rgba(255,158,184,0.55) | Arts card or picture background. For later. |
| `tint-business` | rgba(220,170,30,0.36) | rgba(255,214,110,0.58) | Business card or picture background. For later. |
| `dot-music` | #c2b4ff | #7a4dff | Calendar dot for a music event. |
| `dot-food` | #ff9d4d | #d9640c | Calendar dot for a food event. |
| `dot-sports` | #93c0ff | #1f6fe0 | Calendar dot for a sports event. |
| `dot-family` | #3fd39f | #0f8f62 | Calendar dot for a family event. |
| `dot-arts` | #ff85a6 | #d4315f | Calendar dot for an arts event. |
| `dot-business` | #f0c64a | #94700a | Calendar dot for a business event. |
| `ok` | #7fe3b4 | #0c6242 | It worked: paid, checked in. |
| `ok-bg` | #143a31 | #d8f3e6 | Box behind ok. |
| `warn` | #ffd27a | #704b00 | Needs attention: waiting, few places left. |
| `warn-bg` | #41321a | #fdeccb | Box behind warn. |
| `bad` | #ffbcc5 | #a81c38 | Went wrong: error, cancelled. Also the delete button. |
| `bad-bg` | #47202f | #fde0e5 | Box behind bad. |

Event types: put `m-music`, `m-food`, `m-sports`, `m-family`, `m-arts` or `m-business` on the ticket or dot.
Start with the first four. New type: add `tint-` and `dot-` in both themes, a class, and a picture.

## Pages

Every page: `<div class="m-page m-page--quiet">`, then `m-bar`, then `<main class="m-wrap m-main">`, then `m-nav`.
Only the home page uses `m-page m-home`, with the big search bar and more light.

| Page | Layout |
|---|---|
| Home | Search in the middle, calendar, event types, list of event tickets. |
| Event page | Two columns on web: story on the left, a card with tickets on the right (360px wide, 32px apart). One column on phones, with the price and button fixed at the bottom. |
| Login, sign up, forms | One card in the middle, 480px wide. Nothing else. |
| My tickets | A list of event tickets. Open one to see its QR code on a white box. |
| Organizer | Menu on the left (200px), content on the right, 32px apart. Number cards first, then rows. |

Home, top to bottom on web: bar 76, space 64, headline + lead + search (20 apart), space 64, calendar and event
types (24 apart), space 48, title and list (24 apart), space 64. See `home.html`.

A QR code is always black on a white box with 16 padding, in both themes, or phones cannot read it.

## Parts

### Button

- 48px tall, 24px left and right, 8px between icon and words.
- One main button in each area. The others are soft or text.
- Say what happens: "Get tickets", not "Submit".
- The red button is only for deleting or cancelling, and only inside a dialog.

```html
<div class="m-row">
  <button class="m-btn" type="button"><!-- icon: ticket -->Get tickets</button>
  <button class="m-btn m-btn--soft" type="button"><!-- icon: link -->Copy link</button>
  <button class="m-btn m-btn--text" type="button">Show all</button>
  <button class="m-btn m-btn--bad" type="button">Cancel event</button>
  <button class="m-btn" type="button" disabled>Sold out</button>
  <button class="m-round" type="button" aria-label="Settings"><!-- icon: settings --></button>
</div>
```

### Event type ticket

- Use it only for event types, at most 4 in a row on web and 2 on phones.
- The cut corners and the tear line sit at the same height: 248px on web, 188px on phones.
- Chosen: a 3px line in the main colour. Tap again to clear.
- This is the card to animate later: move the picture, not the card.

```html
<button class="m-type m-music" type="button" aria-pressed="false">
  <span class="m-type__top"><img class="m-pic" src="pictures/note.webp" alt=""></span>
  <span class="m-type__tear"></span>
  <span class="m-type__text"><strong class="m-card-big">Music</strong><span>2 events</span></span>
</button>
```

### Event ticket

- Use it for every list of events, and for "My tickets".
- The stub shows day, date and price, always in this order. Free events say "Free".
- If the organizer added a photo, use `class="m-photo"` in place of `m-pic`. It fills the left side.
- Past or cancelled: add `m-ticket--off` and a label.

```html
<a class="m-ticket m-sports" href="#">
  <span class="m-ticket__pic"><img class="m-pic" src="pictures/trophy.webp" alt=""></span>
  <span class="m-ticket__text"><strong class="m-card-title">Desert Sunrise Run</strong><span class="m-dim">6:15 am<br>Al Qudra Track</span></span>
  <span class="m-ticket__stub"><span class="m-dim">Sat</span><strong class="m-ticket__date">16</strong><span class="m-price">Free</span></span>
</a>
```

### Week calendar

- A day with events has a soft box and one dot for each event, at most 3.
- The chosen day is filled with the main colour.
- A day without events has no box but can still be tapped. It shows the empty message.

```html
<section class="m-card m-week" aria-label="This week">
  <div><h2 class="m-card-big">This week</h2><span class="m-dim">January 2027</span></div>
  <div class="m-week__days">
    <button class="m-day m-day--events" type="button" aria-pressed="false">Sat<strong>16</strong><span class="m-day__dots"><i class="m-sports"></i><i class="m-family"></i></span></button>
    <button class="m-day" type="button" aria-pressed="false">Mon<strong>18</strong><span class="m-day__dots"></span></button>
  </div>
</section>
```

### Search bar

- Big: 68px tall on web, 60px on phones, at most 600px wide. Only in the middle of the home page.
- Small: 48px, inside the top bar.
- On the home page it starts big in the middle. After scrolling it moves to the top bar. On all other pages it is always in the top bar.

```html
<div class="m-stack">
  <form class="m-search" role="search"><!-- icon: search --><input type="search" aria-label="Search events" placeholder="Search events in Dubai"></form>
  <form class="m-search m-search--small" role="search" style="max-width: 460px"><!-- icon: search --><input type="search" aria-label="Search events, top bar" placeholder="Search events in Dubai"></form>
</div>
```

### Card

- Padding 24px on web, 16px on phones. Space between its parts 16px.
- Never put a card inside a card. Use a soft box or a line instead.
- Do not use a card for one line of text.

```html
<div class="m-grid">
  <section class="m-card m-card--stack">
    <h3 class="m-card-title">When and where</h3>
    <div class="m-fact"><!-- icon: calendar -->Friday 15 January, 8:00 pm</div>
    <div class="m-fact"><!-- icon: place -->Creekside Courtyard, Dubai</div>
  </section>
  <section class="m-card">
    <span class="m-dim">Tickets sold</span>
    <div class="m-number">142 of 200</div>
    <div class="m-progress" role="img" aria-label="71 percent sold" style="margin-top: var(--space-16)"><i style="width: 71%"></i></div>
  </section>
</div>
```

### Form field

- 52px tall. Name above the field, always visible. Never use only a placeholder.
- 8px from the name to the field to the help text. 24px between two fields.
- Forms are one column, at most 480px wide.
- An error says what is wrong and how to fix it, under the field.

```html
<form class="m-stack" style="max-width: 480px">
  <div class="m-field"><label for="d-email">Email</label><input class="m-input" id="d-email" type="email" placeholder="you@example.com" aria-describedby="d-help"><span class="m-help" id="d-help">We send your ticket to this address.</span></div>
  <div class="m-field"><label for="d-code">Code from the email</label><input class="m-input" id="d-code" inputmode="numeric" value="1234" aria-invalid="true" aria-describedby="d-error"><span class="m-error" id="d-error"><!-- icon: alert -->The code has 6 numbers. You typed 4.</span></div>
  <button class="m-btn m-btn--wide" type="button">Continue</button>
</form>
```

### Choosing tickets

- The round buttons are 44px, 4px from the number.
- Turn off minus at 0 and plus at the limit.

```html
<section class="m-card" style="max-width: 480px"><div class="m-rows">
  <div><div class="m-rows__text"><strong class="m-strong">Regular</strong><div class="m-small m-dim">Standing, shared tables</div><span class="m-price">AED 80</span></div>
    <div class="m-count"><button type="button" aria-label="Fewer Regular">&minus;</button><output>2</output><button type="button" aria-label="More Regular">+</button></div></div>
  <div><div class="m-rows__text"><strong class="m-strong">VIP</strong><div class="m-small m-dim">Reserved front table</div><span class="m-price">AED 220</span></div>
    <div class="m-count"><button type="button" aria-label="Fewer VIP">&minus;</button><output>0</output><button type="button" aria-label="More VIP">+</button></div></div>
</div></section>
```

### Rows in a card

- For guests, orders and ticket types. Each row is at least 72px tall with a thin line between rows.
- Name first, small detail under it, one action or label on the right.

```html
<section class="m-card">
  <div class="m-row"><h3 class="m-card-title">Guests</h3><button class="m-btn m-btn--text m-push" type="button"><!-- icon: download -->Download list</button></div>
  <div class="m-rows">
    <div><div class="m-rows__text"><strong class="m-strong">Sara Ahmed</strong><div class="m-small m-dim">VIP</div></div><span class="m-label m-ok"><!-- icon: check -->Checked in</span></div>
    <div><div class="m-rows__text"><strong class="m-strong">Omar Khan</strong><div class="m-small m-dim">Regular</div></div><span class="m-label m-warn">Waiting</span></div>
    <div><div class="m-rows__text"><strong class="m-strong">Nadia Rahman</strong><div class="m-small m-dim">Regular</div></div><button class="m-btn m-btn--soft" type="button">Check in</button></div>
  </div>
</section>
```

### Labels and messages

- Green: done. Yellow: needs attention. Red: went wrong. Always with words, never only the colour.
- Messages stay in the page, above the thing they talk about.

```html
<div class="m-stack">
  <div class="m-row"><span class="m-label">Music</span><span class="m-label m-ok"><!-- icon: check -->Paid</span><span class="m-label m-warn">3 places left</span><span class="m-label m-bad">Cancelled</span></div>
  <div class="m-note m-ok" role="status"><!-- icon: check --><span>Your ticket is on its way to sara@example.com.</span></div>
  <div class="m-note m-bad" role="alert"><!-- icon: alert --><span>The payment did not go through. No money was taken. Try another card.</span></div>
</div>
```

### Empty message

- Say what is missing and give one thing to do.

```html
<section class="m-card m-empty"><img class="m-pic" src="pictures/ticket.webp" alt=""><h3 class="m-card-title">No tickets yet</h3><p class="m-dim">Tickets you book show up here.</p><button class="m-btn" type="button">Find an event</button></section>
```

### Dialog

- Only for a question that must be answered now. Solid background, never glass.
- 32px padding on web, 24px on phones. At most 480px wide, over the dark `scrim`.

```html
<section class="m-dialog" role="dialog" aria-modal="true" aria-labelledby="dlg"><h3 class="m-card-big" id="dlg">Cancel this event?</h3><p class="m-dim">All 142 guests get an email, and paid tickets are refunded. You cannot undo this.</p><div class="m-row"><button class="m-btn m-btn--soft" type="button">Keep event</button><button class="m-btn m-btn--bad" type="button">Cancel event</button></div></section>
```

### Parts added with the website

| Class | Use |
|---|---|
| `m-fill` | On every page next to `m-page`: the bottom menu stays at the bottom of short pages |
| `m-split`, `m-split__side` | Event page: content, and a 360px card on the right. One column under 900px |
| `m-split m-split--menu`, `m-menu` | Organizer: 200px menu on the left. On phones the menu is a row that scrolls |
| `m-form` | A column of form cards, at most 480px wide |
| `m-cover`, `m-face` | Event photo (320px tall, 220 on phones), round profile photo (64px) |
| `m-qr` | White box for a QR code, 16px padding, in both themes |
| `m-check` | Checkbox with words, 48px tall |
| `m-buy` | Phones: price and button fixed at the bottom of the event page |
| `m-scan` | Square box for the camera |
| `m-wait` | Quiet box while something loads. It does not move |
| `m-other` | Event types that have no own colour yet |
| `m-grid--numbers` | Number cards, 200px or wider, next to each other |
| `m-input--short`, `m-input--file` | A choice in a row of buttons, a file field |
| `m-btn--soft` with `aria-pressed="true"` | A chosen filter: filled with the main colour |

The bottom menu is not on order and ticket pages, so that it never covers a QR code.

```html
<div class="m-row"><button class="m-btn m-btn--soft" type="button" aria-pressed="true">Free</button><button class="m-btn m-btn--soft" type="button" aria-pressed="false">Online</button></div>
<label class="m-check"><input type="checkbox" checked>Email: news about my events</label>
<div class="m-wait" role="status">Loading…</div>
```

Icons: inline SVG from `icons/`, `class="m-icon"`, 20px, colour of the text.

## Emails

- All emails use `backend/communication/templates/email/base.html`. Change the look there, once.
- Only the light theme: email programs change dark colours in their own way.
- Write every style on the element itself, with solid colours. No style sheet, web font or 3D picture.
- At most 480px wide, 20px at the sides. One main button, from `email/_button.html`.
- The band with the tear line says what this is about. Purple: normal. Green: good news. Yellow:
  needs attention. Red: cancelled.
- QR codes are inside the email, 200px, black on white. The ticket code is written under each.
- Always change the `.txt` file next to it too.

## Movement

Hover and press 150ms (`--quick`). Changing place 400ms (`--move`). No endless movement. Later the owner wants
event type cards to move: move only the picture, once, on tap or hover. Respect "reduce motion".

## Rules

**Do**

- Use only the colours, spaces and sizes in this guide.
- Keep one main button in each area.
- Keep coloured cards for event types, so a colour always means the same thing.
- Check every page in dark and light, and at 360px width.
- Give every picture button a name for screen readers.

**Do not**

- Do not add a new colour, shadow or font for one page.
- Do not put the soft lights on cards or make them stronger.
- Do not put glass on glass.
- Do not use text smaller than 14px.
- Do not use the 3D pictures as small icons. Under 80px use a line icon.

## Before a page is finished

- [ ] Spaces come only from the list: 4, 8, 12, 16, 20, 24, 32, 48, 64.
- [ ] Cards: 28px corners, 24px padding on web, 16px on phones.
- [ ] Page sides: 24px on web, 20px on phones. Content at most 1120px wide.
- [ ] Everything you can tap is at least 44px tall.
- [ ] It works in dark and light.
- [ ] It works at 360px width with no sideways scrolling.
- [ ] You can use it with only the keyboard, and you can see where you are.
- [ ] Loading, empty and error states exist.
