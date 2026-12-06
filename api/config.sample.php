<?php
// Copy this file to config.php (same folder) on the server and fill it in.
// config.php is never committed to GitHub and is blocked from the web by .htaccess.
return [
    // Plant Dr. Mario (Anthropic)
    'api_key' => 'PASTE-YOUR-ANTHROPIC-API-KEY-HERE',
    'model' => 'claude-sonnet-5-5',
    'per_ip_per_day' => 12,
    'global_per_day' => 400,
    // Ask Mario website chat (uses the same api_key). Optional: 'chat_model' => 'claude-haiku-5-5' costs less per chat.
    'chat_per_ip_per_day' => 40,
    'chat_per_ip_per_hour' => 20,
    'chat_global_per_day' => 800,
    // 'chat_enabled' => false,   // uncomment to switch the chat off instantly

    // Shop checkout (Stripe). Use an sk_test_ key first, then switch to sk_live_.
    // Shipping is by order weight (set in the admin page).
    'stripe_secret_key' => 'PASTE-YOUR-STRIPE-SECRET-KEY-HERE',
    'stripe_webhook_secret' => 'PASTE-YOUR-STRIPE-WEBHOOK-SECRET-HERE', // whsec_... (see README) so stock is counted down even if a customer closes the tab
    'automatic_tax' => true,   // needs Stripe Tax turned on in your Stripe dashboard

    // Stock sheet: Google Sheets > File > Share > Publish to web > choose the Stock tab and CSV > Publish, then paste the link here.
    // 'stock_sheet_csv' => 'https://docs.google.com/spreadsheets/d/e/....../pub?gid=0&single=true&output=csv',

    // Email (reminders, wholesale and review alerts, weekly backup)
    'owner_email' => 'mario@mariossupersoil.ca',
    // Best way to send: a real mailbox. Hostinger: Emails > create a mailbox, then use these (host smtp.hostinger.com, port 465).
    // 'smtp_host' => 'smtp.hostinger.com', 'smtp_port' => 465, 'smtp_user' => 'orders@yourdomain.ca', 'smtp_pass' => 'MAILBOX-PASSWORD',
    // Brevo (free 300/day): smtp_host smtp-relay.brevo.com, smtp_port 587, smtp_user = your Brevo SMTP login, smtp_pass = SMTP key, and smtp_from = your verified sender address.
    // Optional: also send every new email sign-up to your n8n email-bot list. Use the production webhook URL from the n8n "New subscriber" workflow and the same secret you typed into that workflow.
    // 'n8n_subscribe_url' => 'https://n8n.srv1111261.hstgr.cloud/webhook/new-subscriber', 'n8n_secret' => 'MAKE-UP-A-LONG-RANDOM-SECRET',
    // Optional: send every paid order to the n8n "New order" workflow so the Orders sheet fills itself (review request and reorder bots). Uses the same n8n_secret as above.
    // 'n8n_order_url' => 'https://n8n.srv1111261.hstgr.cloud/webhook/new-order',
    // Optional: when someone unsubscribes on the website, also mark them Unsubscribed in the bot's Google Sheet (the Thursday bot's unsubscribe webhook).
    // 'n8n_unsubscribe_url' => 'https://n8n.srv1111261.hstgr.cloud/webhook/unsubscribe',
    // Emails are sent From the owner_email address above. (The old mail_from setting is no longer used.)
    'site_url' => 'https://mariossupersoil.ca',   // used in email links
    'cron_key' => 'PASTE-A-RANDOM-KEY-OF-20-OR-MORE-CHARACTERS-HERE', // for the daily job (see README)

    // Owner admin page at /admin/ (at least 10 characters; use something long and unique)
    'admin_password' => 'PASTE-A-LONG-ADMIN-PASSWORD-HERE',
];
