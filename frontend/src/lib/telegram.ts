export function tg() {
  return typeof window !== "undefined" ? window.Telegram?.WebApp : undefined;
}

export function initTelegram() {
  const app = tg();
  if (!app) return;
  app.ready();
  app.expand();
  app.setHeaderColor?.("#08060d");
  app.setBackgroundColor?.("#08060d");
}

export function haptic(style: "light" | "medium" | "heavy" | "soft" | "rigid" = "light") {
  tg()?.HapticFeedback?.impactOccurred(style);
}

export function notify(type: "error" | "success" | "warning" = "success") {
  tg()?.HapticFeedback?.notificationOccurred(type);
}

export function openLink(url: string) {
  const app = tg();
  if (!url) return;
  if (app?.openTelegramLink && /t\.me|telegram\.me/.test(url)) {
    app.openTelegramLink(url);
  } else if (app?.openLink) {
    app.openLink(url);
  } else {
    window.open(url, "_blank", "noopener");
  }
}

export function shareLink(url: string, text: string) {
  const app = tg();
  const share = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
  if (app?.openTelegramLink) app.openTelegramLink(share);
  else window.open(share, "_blank", "noopener");
}

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
