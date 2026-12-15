# Changelog — v5 Highly Professional

Based on v4.2 (login credential text removed, demo buttons only).
Earlier versions untouched. No final PDF / viva slides.

## Real payment only (no demo checkout)
- Demo card payment removed from checkout UI and API: creating a payment
  with any method other than `nayapay_manual` returns HTTP 400.
- Payment is manual NayaPay transfer (Rs 1): account shown to logged-in
  customers, transaction ID/proof upload, Pending verification,
  admin approve/reject, invoice + notifications.
- Historical card-method records/invoices remain readable, labelled
  "Card (historical)". Migration `payments 0003_nayapay_only` sets the
  default method to `nayapay_manual`.
- Seed payments/KB article updated to NayaPay wording.

## Highly professional styling (classic navy/white/blue)
- Design system: refined typography, spacing rhythm, 10px radius, card
  elevation + hover lift, button/form/table/badge/toast/modal polish,
  sticky nav shadow, focus-visible accessibility, skeleton/empty states,
  print retained, fully responsive (1024/860/768/640/480 breakpoints).
- Consistent page headers (breadcrumb + one-line subtitle) on main pages.
- Professional multi-column footer: brand/contact/hours, Services,
  Support and Company links, copyright + PKR note.

## Necessary sections / information
- Home: hero (Browse services / Ask AI Assistant), real stats strip
  (services, average rating, review count, Rs 1), popular services with
  ratings, How it works (3 steps), Why choose us (SLA, technician support,
  AI assistant, NayaPay payments), latest reviews from the reviews API,
  FAQ accordion, CTA band with support hours.
- New pages: About, FAQ, Privacy policy, Terms of service (short,
  honest manual-NayaPay verification wording). Company menu in navbar.
- Contact: support email, hours, response time, faster-help links.
- Service detail: breadcrumb, What's included list by category, price,
  rating/reviews, request/pay actions, payment FAQ link.
- 404: helpful Home / Services / Contact links.
- No roll number/supervisor in UI, no demo credentials displayed,
  Rs 1 PKR pricing retained, all existing features retained.
