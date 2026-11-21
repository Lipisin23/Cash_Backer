import { useEffect, useId, useRef, useState, type ReactNode } from 'react';
import { Check, ChevronDown } from 'lucide-react';
import { BankLogo } from './BankLogo';
import { CardCover } from './CardCover';

export interface CustomSelectOption {
  value: string;
  label: string;
  subtitle?: string;
  bankSlug?: string;
  dotColor?: string;
  icon?: ReactNode;
  cardCover?: {
    slug?: string;
    bankSlug?: string;
    cardName: string;
    bankName?: string;
  };
}

interface CustomSelectProps {
  value: string;
  onChange: (value: string) => void;
  options: CustomSelectOption[];
  placeholder?: string;
  ariaLabel?: string;
  align?: 'left' | 'right';
  className?: string;
}

export function CustomSelect({
  value,
  onChange,
  options,
  placeholder = 'Выберите...',
  ariaLabel,
  align = 'left',
  className = '',
}: CustomSelectProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const listboxId = useId();

  const selectedOption = options.find((opt) => opt.value === value);

  useEffect(() => {
    if (!open) return;

    const handlePointerDown = (event: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false);
      }
    };

    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  const handleSelect = (nextValue: string) => {
    onChange(nextValue);
    setOpen(false);
  };

  return (
    <div
      ref={rootRef}
      className={`custom-select ${open ? 'is-open' : ''} ${className}`.trim()}
    >
      <button
        type="button"
        className={`custom-select-trigger ${selectedOption && selectedOption.value !== '' ? 'has-value' : ''}`}
        onClick={() => setOpen((prev) => !prev)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listboxId}
        aria-label={ariaLabel}
      >
        <span className="custom-select-value">
          {selectedOption ? (
            <>
              {(selectedOption.bankSlug || selectedOption.dotColor) && (
                <BankLogo
                  bankSlug={selectedOption.bankSlug}
                  bankName={selectedOption.subtitle ?? selectedOption.label}
                  accentColor={selectedOption.dotColor}
                  size={17}
                />
              )}
              {selectedOption.icon && (
                <span className="custom-select-icon">{selectedOption.icon}</span>
              )}
              <span className="custom-select-text">
                {selectedOption.subtitle
                  ? `${selectedOption.subtitle} - ${selectedOption.label}`
                  : selectedOption.label}
              </span>
            </>
          ) : (
            <span className="custom-select-placeholder">{placeholder}</span>
          )}
        </span>
        <ChevronDown size={15} className="custom-select-chevron" />
      </button>

      {open && (
        <div
          id={listboxId}
          role="listbox"
          aria-label={ariaLabel}
          className={`custom-select-menu ${align === 'right' ? 'align-right' : ''}`}
        >
          {options.map((opt) => {
            const isSelected = opt.value === value;
            return (
              <button
                key={opt.value || '__empty__'}
                type="button"
                role="option"
                aria-selected={isSelected}
                className={`custom-select-option ${isSelected ? 'is-selected' : ''} ${opt.cardCover ? 'has-cover' : ''}`}
                onClick={() => handleSelect(opt.value)}
              >
                <span className="custom-select-option-main">
                  {opt.cardCover && (
                    <span className="custom-select-cover">
                      <CardCover
                        slug={opt.cardCover.slug}
                        bankSlug={opt.cardCover.bankSlug}
                        cardName={opt.cardCover.cardName}
                        bankName={opt.cardCover.bankName}
                        size="xs"
                      />
                    </span>
                  )}
                  {!opt.cardCover && (opt.bankSlug || opt.dotColor) && (
                    <BankLogo
                      bankSlug={opt.bankSlug}
                      bankName={opt.subtitle ?? opt.label}
                      accentColor={opt.dotColor}
                      size={18}
                    />
                  )}
                  {!opt.cardCover && opt.icon && (
                    <span className="custom-select-icon">{opt.icon}</span>
                  )}
                  <span className="custom-select-option-labels">
                    <span className="custom-select-option-title">{opt.label}</span>
                    {opt.subtitle && (
                      <span className="custom-select-option-sub">
                        {(opt.bankSlug || opt.dotColor) && (
                          <BankLogo
                            bankSlug={opt.bankSlug}
                            bankName={opt.subtitle}
                            accentColor={opt.dotColor}
                            size={14}
                          />
                        )}
                        {opt.subtitle}
                      </span>
                    )}
                  </span>
                </span>
                {isSelected && (
                  <Check size={15} className="custom-select-check" />
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
