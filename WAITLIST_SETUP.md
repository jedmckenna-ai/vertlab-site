# Website email collection and analytics

Waitlist signups are saved in the VertLab Supabase project, public.website_waitlist. In Supabase Table Editor, open website_waitlist to view/export emails. No emails are sent automatically. The launch-email-v1 consent records permission for launch notifications.

The anonymous website-waitlist Edge Function validates origin, email and request size; the table is inaccessible to anonymous/authenticated API clients. A honeypot rejects basic bot submissions. Only successful server responses show signup confirmation. Existing browser-only emails cannot be recovered centrally.

GA4 Measurement ID: G-ZSNW5ZJGZ2. Stream ID: 16531552546. A separate VertLab Website property in the existing Google Analytics account. Analytics loads only after visitors choose Allow analytics. The generate_lead event fires only after signup succeeds, with form_location and method, never email/form values. Privacy disclosure is updated. No advertising signals enabled.

Deploy static assets to Cloudflare Pages vertlab. Backend schema lives in supabase/migrations; Edge Function deploy command: supabase functions deploy website-waitlist --remote=oetgsxxbolrhhhesagae --no-verify-jwt.
