# The Android app

Research Agent for Android puts the web page on your phone, laid out like the Claude Android app, with the phone's own speech recognition for the microphone and notifications that arrive even when the app is closed. It is a [Capacitor](https://capacitorjs.com) app: a small Android shell around its own copy of the built web page, so every page, card and button is the same code as on the desktop.

!!! note "Notifications are switched on"
    The app was copied from trading-agent's along with the rest of the project, and its package name is `com.pramodathani.researchagent`. Notifications need research-agent to be registered as a second Android app in the Firebase project that trading-agent already uses. That was done on 18 October 2026 with [step 2](#2-firebase-for-notifications), and `[push] enabled` is `true` in `research_agent.toml`. Everything else in the app works without notifications.

The app talks to the gateway on this computer over [Tailscale](https://tailscale.com), a private network between your own devices. The gateway keeps listening on 127.0.0.1 only; `tailscale serve` gives it an HTTPS address that only your devices can reach, wherever the phone is.

<figure class="diagram">
--8<-- "docs/assets/diagrams/android-app.svg"
<figcaption>The orange dot is a call from the app, which travels over Tailscale to <code>tailscale serve</code> and on to the gateway. The blue dots are what comes back: answers and live events the same way, and notifications through Firebase Cloud Messaging, which can wake the phone when the app is closed.</figcaption>
</figure>

## What the app looks like

At up to 760 pixels wide, the web page switches to a phone layout, so the same layout also appears in a phone's browser.

| Part | On the phone |
|---|---|
| Header | ☰ on the left, the Research Analyst's name in the centre (tap it to switch Research Analysts), the connection dot, and the details button |
| ☰ menu | A drawer that slides in from the left with every page, the theme switch and **Forget token** |
| Chat | Your messages on the right in bubbles, the Research Analyst's answers full width, as in the Claude app |
| Message box | A rounded card at the bottom: the text on top, then **+** to attach, the model chip, the microphone and a round send button. Enter adds a new line; the send button sends |
| Details | The side panel's cards (Research Analyst, model, context, tools, outputs) slide up as a sheet from the bottom |
| Back button | Closes the drawer or the sheet first, then goes back a page; from the chat it puts the app in the background |
| Files and links | A document or picture from a Research Analyst opens in the phone's viewer for its type; a link opens in an in-app browser sheet |

The app opens on the chat. The microphone uses Android's speech recognizer, which on most phones is Google's speech service: the words appear in the box as you speak, and listening stops when you pause or tap the microphone again. Android asks for the microphone the first time.

## Setting it up

### 1. Tailscale

1. Install Tailscale on this computer and sign in:

    ```bash
    curl -fsSL https://tailscale.com/install.sh | sh
    sudo tailscale up
    ```

2. Install **Tailscale** from the Play Store on the phone and sign in with the same account.
3. In the Tailscale admin console, on the **DNS** page, turn on **MagicDNS** and **HTTPS Certificates**.
4. Publish the gateway to your devices, in the background so it survives restarts:

    ```bash
    sudo tailscale serve --bg 8140
    tailscale serve status
    ```

    The status shows the address, such as `https://desktop.tail1234.ts.net`. It is reachable only from devices signed in to your Tailscale account. If trading-agent's gateway is already published on the same computer, give research-agent its own HTTPS port, for example `sudo tailscale serve --bg --https=8443 8140`, and sign in to that address.

### 2. Firebase, for notifications

Notifications go through Google's Firebase Cloud Messaging, because only Google's servers can wake an Android app that is closed. A Firebase project can hold several Android apps, so research-agent does not need a project of its own: it is added as a second app to the project trading-agent already uses. It does need that second app, because trading-agent's app is registered for trading-agent's package name.

1. At [console.firebase.google.com](https://console.firebase.google.com), open the project trading-agent already uses.
2. On the project overview, choose **Add app**, then Android, and give the package name `com.pramodathani.researchagent`. Download the `google-services.json` it offers and put it in `frontend/android/app/`. Git ignores it.
3. Under **Project settings → Service accounts**, generate a private key. A key belongs to the whole project, so the key trading-agent uses would work too, but a separate one can be revoked without affecting trading-agent. Keep the file outside the repository, readable only by you, and name it in `.env`:

    ```bash
    RESEARCH_AGENT_FIREBASE_SERVICE_ACCOUNT_FILE=~/.config/research-agent/firebase-service-account.json
    ```

4. Switch push on in `research_agent.toml`, where it is `false` today, and restart the gateway:

    ```toml
    [push]
    enabled = true
    ```

### 3. Build and install the app

The app is built on this computer and installed over USB. It needs Java 21 at `~/.local/opt/jdk-21` and the Android SDK at `~/Android/Sdk`, with the platform tools, `platforms;android-36` and `build-tools;36.0.0`.

1. On the phone, open **Settings → About phone** (on Samsung, **Software information**), tap **Build number** seven times, then turn on **Developer options → USB debugging**.
2. Connect the phone with a data cable and tap **Allow** when it asks to allow USB debugging.
3. Build and install in one step:

    ```bash
    source ~/.nvm/nvm.sh && cd frontend && npm run android
    ```

    `npm run android` builds the web page, copies it into the Android project (`cap sync`), builds the debug app with Gradle and installs it with `adb install -r`. The same work is also available in three parts: `android:sync` (build and copy the page), `android:build` (the app) and `android:install`.

Run it again after any change to the web page, because the app carries its own copy of the page.

### 4. Sign in

Open **Research Agent** on the phone. The first page asks for the gateway's Tailscale address and the access token, the value of `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env`; both are kept on the phone. After signing in, the app asks to show notifications and registers the phone with the gateway.

## Notifications

`[push] notifications` chooses what is pushed. The names are Telegram's, without daily summaries, plus `requests`, and the table below lists all six.

| Name | What is pushed |
|---|---|
| `model_switches` | A Research Analyst moved to another model |
| `job_results` | A scheduled job finished |
| `research_analyst_reports` | What a Research Analyst said when it woke on its own, such as at a scheduled check or when one of its long jobs ended |
| `messages` | A Research Analyst's `send_message`, marked when urgent |
| `errors` | A turn failed |
| `requests` | A Research Analyst asks a question or presents a plan, or an action waits for your permission |

The app shows every notification in an Android notification channel whose id is `research`. The gateway's Firebase sender names the same id, so the two must always be changed together.

Each notification is titled with its Research Analyst, and tapping it opens that Research Analyst's chat. A permission request lapses after `[approvals] expiry_minutes`, so its notification is the one to act on quickly.

**Settings → Phones** lists the registered phones, each with **Send test** and **Remove**. A phone that uninstalls the app is removed by itself the next time Firebase reports its token as gone.

The text of every notification passes through Google's servers on its way to the phone.

## Testing over USB without Tailscale

A gateway on this computer can be reached from the phone through the USB cable. `adb reverse` makes the phone's `localhost:8140` lead to port 8140 here:

```bash
~/Android/Sdk/platform-tools/adb reverse tcp:8140 tcp:8140
```

Sign in to `http://localhost:8140`. A test gateway on another port works the same way with that port. Android normally refuses plain `http://`, so debug builds alone allow it for `localhost` (`frontend/android/app/src/debug/`); release builds keep the block. Reinstalling the app drops the `adb reverse` rule, so set it again after each install.

The app's WebView can be inspected from Chrome on this computer at `chrome://inspect`, because debug builds allow it.
