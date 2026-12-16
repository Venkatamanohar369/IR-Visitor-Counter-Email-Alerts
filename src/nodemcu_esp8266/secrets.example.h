// Copy this file to "secrets.h" (same folder) and fill in your own details.
// secrets.h is in .gitignore, so it will not be uploaded to GitHub.
//
//   macOS / Linux:  cp secrets.example.h secrets.h
//   Windows:        copy secrets.example.h secrets.h
//
// (Running `python run.py config` or `python run.py setup` handles this for you.)

#ifndef SECRETS_H
#define SECRETS_H

// ---- Wi-Fi (2.4 GHz only, the ESP8266 can't do 5 GHz) ----
#define WIFI_SSID_1      "<YOUR_WIFI_SSID>"
#define WIFI_PASSWORD_1  "<YOUR_WIFI_PASSWORD>"

// ---- Gmail ----
// Use an App Password, NOT your normal Gmail password.
// Google account -> Security -> 2-Step Verification -> App passwords.
#define SENDER_EMAIL     "<YOUR_SENDER_EMAIL@gmail.com>"
#define SENDER_APP_PASS  "<YOUR_16_CHAR_APP_PASSWORD>"
#define RECIPIENT_EMAIL  "<YOUR_RECIPIENT_EMAIL@gmail.com>"

// ---- ThingSpeak (optional) ----
// Leave the placeholder as it is if you don't want cloud logging;
// the sketch notices and simply skips it.
#define THINGSPEAK_WRITE_API_KEY "<YOUR_THINGSPEAK_WRITE_API_KEY>"
#define THINGSPEAK_CHANNEL_ID    "<YOUR_THINGSPEAK_CHANNEL_ID>"

// ---- Optional tuning (uncomment to change) ----
// Minimum gap between two emails. Events that happen inside the gap are
// merged into one email so Gmail doesn't block you for spamming.
// #define EMAIL_MIN_INTERVAL_MS 10000UL

#endif // SECRETS_H
