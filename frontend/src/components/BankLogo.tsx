import { useId } from 'react';

interface BankLogoProps {
  bankSlug?: string;
  bankName?: string;
  accentColor?: string;
  size?: number;
}

function renderLogoSvg(
  slug: string | undefined,
  bankName: string | undefined,
  accentColor: string | undefined,
  uid: string
) {
  switch (slug) {
    case 'alfa':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#EF3124" />
          <path d="M12 5.2 7.3 16.5h2.3l1-2.6h2.8l1 2.6h2.3L12 5.2Zm-.7 6.8.7-2 .7 2h-1.4Z" fill="#fff" />
          <rect x="7.5" y="17.8" width="9" height="1.8" rx="0.9" fill="#fff" />
        </svg>
      );
    case 't-bank':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#FFDD2D" />
          <path d="M6.5 6.5h11v5.6c0 3.6-2.4 5.7-5.5 6.7-3.1-1-5.5-3.1-5.5-6.7V6.5Z" fill="#18181B" fillOpacity="0.1" />
          <path d="M7.5 7.5h9v2.4h-3.2v7.2h-2.6V9.9H7.5V7.5Z" fill="#18181B" />
        </svg>
      );
    case 'sber':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <defs>
            <linearGradient id={`${uid}-sber`} x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#21A038" />
              <stop offset="100%" stopColor="#16C652" />
            </linearGradient>
          </defs>
          <circle cx="12" cy="12" r="11" fill={`url(#${uid}-sber)`} />
          <path
            d="M17.2 8.2a6.4 6.4 0 1 0 1 3.8"
            fill="none"
            stroke="#fff"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <path
            d="m9.2 11.4 2.8 2 5.2-3.9"
            fill="none"
            stroke="#fff"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'vtb':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#009FDF" />
          <path d="M7 7.5h10.8l-.8 2.2H6.2L7 7.5Z" fill="#fff" />
          <path d="M6.2 11h10.8l-.8 2.2H5.4l.8-2.2Z" fill="#fff" />
          <path d="M5.4 14.5h10.8l-.8 2.2H4.6l.8-2.2Z" fill="#fff" />
        </svg>
      );
    case 'ozon':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#005BFF" />
          <circle cx="12" cy="12" r="5.5" fill="none" stroke="#fff" strokeWidth="2.8" />
        </svg>
      );
    case 'yandex':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <defs>
            <linearGradient id={`${uid}-ya`} x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FF3B30" />
              <stop offset="100%" stopColor="#D91B68" />
            </linearGradient>
          </defs>
          <rect width="24" height="24" rx="6" fill={`url(#${uid}-ya)`} />
          <path
            d="M15.2 6v12h-2.3v-4.7h-1.3L9.4 18H7l2.5-5.1c-1.3-.6-2.1-1.7-2.1-3.3 0-2.3 1.6-3.6 4.4-3.6h3.4Zm-2.3 5.4V8h-1.2c-1.2 0-1.9.6-1.9 1.7s.7 1.7 1.9 1.7h1.2Z"
            fill="#fff"
          />
        </svg>
      );
    case 'wb':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <defs>
            <linearGradient id={`${uid}-wb`} x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#A824D6" />
              <stop offset="100%" stopColor="#EE2B85" />
            </linearGradient>
          </defs>
          <rect width="24" height="24" rx="6" fill={`url(#${uid}-wb)`} />
          <text
            x="12"
            y="15.2"
            textAnchor="middle"
            fill="#fff"
            fontSize="9.5"
            fontWeight="800"
            fontFamily="system-ui, sans-serif"
          >
            WB
          </text>
        </svg>
      );
    case 'gazprombank':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#0052B4" />
          <path
            d="M17.5 6.8c-4.8.6-8.4 3.8-9.2 8.2-.2 1.2 0 2.2.2 3 2.5-.3 5.2-1.8 6.8-4.2 1.1-1.7 1.8-4.1 2.2-7Z"
            fill="#FF7A00"
          />
          <path
            d="M14.2 11.2c-2.8.8-5.1 2.9-5.8 5.9 2.4-.5 4.4-2.1 5.3-4.1.2-.6.4-1.2.5-1.8Z"
            fill="#00B5FF"
          />
        </svg>
      );
    case 'mts':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#E30611" />
          <path
            d="M7 16.5V7.5h2.4l2.6 4.7 2.6-4.7H17v9h-2.1v-5.3l-2.3 4.1h-1.2L9.1 11.2v5.3H7Z"
            fill="#fff"
          />
        </svg>
      );
    case 'raiffeisen':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#FEE600" />
          <path
            d="m7.2 7.2 9.6 9.6m0-9.6-9.6 9.6"
            stroke="#18181B"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
        </svg>
      );
    case 'sovcombank':
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill="#003DA5" />
          <path
            d="M7.5 14.5a4.5 4.5 0 1 1 9 0"
            fill="none"
            stroke="#fff"
            strokeWidth="2.5"
            strokeLinecap="round"
          />
          <rect x="6.5" y="15.8" width="11" height="2.4" rx="1.2" fill="#EF3124" />
        </svg>
      );
    default: {
      const initial = (bankName?.trim()[0] ?? 'Б').toUpperCase();
      return (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <rect width="24" height="24" rx="6" fill={accentColor || '#059669'} />
          <text
            x="12"
            y="16"
            textAnchor="middle"
            fill="#fff"
            fontSize="12"
            fontWeight="700"
            fontFamily="system-ui, sans-serif"
          >
            {initial}
          </text>
        </svg>
      );
    }
  }
}

export function BankLogo({ bankSlug, bankName, accentColor, size = 18 }: BankLogoProps) {
  const uid = useId();
  return (
    <span
      className="bank-logo-badge"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      {renderLogoSvg(bankSlug, bankName, accentColor, uid)}
    </span>
  );
}
