/// <reference types="vite/client" />

interface TelegramWebApp {
  initData: string;
  initDataUnsafe: { user?: { id: number; first_name: string; last_name?: string; username?: string } };
  ready: () => void;
  expand: () => void;
  colorScheme: string;
  themeParams: Record<string, string>;
  setHeaderColor?: (color: string) => void;
  setBackgroundColor?: (color: string) => void;
  HapticFeedback?: { impactOccurred: (style: string) => void; notificationOccurred: (type: string) => void };
  openTelegramLink?: (url: string) => void;
  openLink?: (url: string) => void;
  BackButton?: { show: () => void; hide: () => void; onClick: (cb: () => void) => void; offClick: (cb: () => void) => void };
  close?: () => void;
  showAlert?: (message: string) => void;
  MainButton?: { setText: (t: string) => void; show: () => void; hide: () => void; onClick: (cb: () => void) => void };
  isExpanded?: boolean;
  viewportStableHeight?: number;
}

interface Window {
  Telegram?: { WebApp: TelegramWebApp };
}
