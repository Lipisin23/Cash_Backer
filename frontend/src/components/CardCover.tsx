import { useState } from 'react';
import { getCardCover } from '../utils/cardCovers';

interface CardCoverProps {
  slug?: string;
  bankSlug?: string;
  cardName: string;
  bankName?: string;
  size?: 'xs' | 'sm' | 'md' | 'lg';
}

export function CardCover({
  slug,
  bankSlug,
  cardName,
  bankName,
  size = 'md',
}: CardCoverProps) {
  const [imgFailed, setImgFailed] = useState(false);
  const cover = getCardCover({ slug, bankSlug, cardName, bankName });

  return (
    <div
      className={`card-cover card-cover-${size}`}
      style={{ background: cover?.fallbackBg ?? 'linear-gradient(135deg, #059669, #064e3b)' }}
      title={cardName}
    >
      {cover && !imgFailed ? (
        <img
          src={cover.src}
          alt={cardName}
          loading="lazy"
          onError={() => setImgFailed(true)}
        />
      ) : (
        <span className="card-cover-fallback">{bankName ?? cardName}</span>
      )}
    </div>
  );
}
