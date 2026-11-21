import { useEffect, useRef, useState, type RefObject } from 'react';
import { PiggyBank } from 'lucide-react';

interface InteractivePiggyBankProps {
  targetRef: RefObject<HTMLElement | null>;
}

const TOTAL_DURATION_MS = 2680;

function clamp01(value: number): number {
  return Math.max(0, Math.min(1, value));
}

function easeInOutQuad(t: number): number {
  return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
}

function easeOutQuad(t: number): number {
  return 1 - (1 - t) * (1 - t);
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

export function InteractivePiggyBank({ targetRef }: InteractivePiggyBankProps) {
  const buttonRef = useRef<HTMLButtonElement>(null);
  const moverRef = useRef<HTMLSpanElement>(null);
  const spriteRef = useRef<HTMLSpanElement>(null);
  const shadowRef = useRef<HTMLSpanElement>(null);
  const rafRef = useRef<number | null>(null);
  const [isAnimating, setIsAnimating] = useState(false);

  const resetTransforms = () => {
    if (moverRef.current) moverRef.current.style.transform = '';
    if (spriteRef.current) spriteRef.current.style.transform = '';
    if (shadowRef.current) {
      shadowRef.current.style.transform = '';
      shadowRef.current.style.opacity = '0';
    }
  };

  useEffect(() => {
    return () => {
      if (rafRef.current !== null) {
        cancelAnimationFrame(rafRef.current);
      }
    };
  }, []);

  const handleClick = () => {
    if (isAnimating) return;
    const button = buttonRef.current;
    const mover = moverRef.current;
    const sprite = spriteRef.current;
    const target = targetRef.current;
    if (!button || !mover || !sprite || !target) return;

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      sprite.animate(
        [
          { transform: 'translateY(0) scale(1, 1)' },
          { transform: 'translateY(-6px) scale(0.95, 1.08)' },
          { transform: 'translateY(0) scale(1, 1)' },
        ],
        { duration: 360, easing: 'ease-out' }
      );
      return;
    }

    const pigRect = button.getBoundingClientRect();
    const textRect = target.getBoundingClientRect();
    const pigCx = pigRect.left + pigRect.width / 2;
    const restFeetY = pigRect.top + pigRect.height / 2 + 6.5;

    const startX = Math.max(20, textRect.left + 8 - pigCx);
    const endX = Math.max(startX + 28, textRect.right - 8 - pigCx);
    const onTextY = textRect.top + 2 - restFeetY;
    const jumpPeakLift = 26;

    setIsAnimating(true);
    const t0 = performance.now();

    const frame = (now: number) => {
      const elapsed = now - t0;

      let x = 0;
      let y = 0;
      let facing = 1;
      let scaleX = 1;
      let scaleY = 1;
      let rot = 0;
      let shadowAlpha = 0.28;
      let shadowScale = 1;
      let shadowY = 0;

      if (elapsed < 130) {
        // 1. Предпрыжковое приседание на месте
        const u = clamp01(elapsed / 130);
        const squash = Math.sin(u * Math.PI * 0.5);
        scaleX = 1 + 0.16 * squash;
        scaleY = 1 - 0.2 * squash;
        y = 2 * squash;
        shadowAlpha = 0.25 + 0.1 * squash;
      } else if (elapsed < 530) {
        // 2. Прыжок по параболе на начало текста
        const u = clamp01((elapsed - 130) / 400);
        const arc = 4 * u * (1 - u);
        x = lerp(0, startX, easeOutQuad(u));
        y = lerp(0, onTextY, u) - jumpPeakLift * arc;
        rot = -14 * Math.sin(u * Math.PI);
        scaleX = 1 - 0.08 * arc;
        scaleY = 1 + 0.1 * arc;
        shadowY = lerp(0, onTextY, u);
        shadowScale = 1 - 0.45 * arc;
        shadowAlpha = 0.28 - 0.16 * arc;
      } else if (elapsed < 640) {
        // 3. Мягкое приземление на текст
        const u = clamp01((elapsed - 530) / 110);
        const bounce = Math.sin(u * Math.PI);
        x = startX;
        y = onTextY + 1.5 * bounce;
        scaleX = 1 + 0.15 * bounce;
        scaleY = 1 - 0.16 * bounce;
        shadowY = onTextY;
      } else if (elapsed < 1240) {
        // 4. Пробежка слева направо по тексту
        const u = clamp01((elapsed - 640) / 600);
        const walkU = easeInOutQuad(u);
        const stepPhase = u * 5 * Math.PI;
        x = lerp(startX, endX, walkU);
        y = onTextY - Math.abs(Math.sin(stepPhase)) * 3.5;
        rot = Math.sin(stepPhase * 2) * 6.5;
        shadowY = onTextY;
        shadowScale = 0.96 - Math.abs(Math.sin(stepPhase)) * 0.14;
      } else if (elapsed < 1440) {
        // 5. Разворот в конце текста налево с лёгким подскоком
        const u = clamp01((elapsed - 1240) / 200);
        x = endX;
        y = onTextY - 4.5 * Math.sin(u * Math.PI);
        facing = Math.cos(easeInOutQuad(u) * Math.PI);
        shadowY = onTextY;
        shadowScale = 1 - 0.18 * Math.sin(u * Math.PI);
      } else if (elapsed < 1980) {
        // 6. Пробежка обратно справа налево по тексту
        const u = clamp01((elapsed - 1440) / 540);
        const walkU = easeInOutQuad(u);
        const stepPhase = u * 5 * Math.PI;
        facing = -1;
        x = lerp(endX, startX, walkU);
        y = onTextY - Math.abs(Math.sin(stepPhase)) * 3.5;
        rot = Math.sin(stepPhase * 2) * 6.5;
        shadowY = onTextY;
        shadowScale = 0.96 - Math.abs(Math.sin(stepPhase)) * 0.14;
      } else if (elapsed < 2090) {
        // 7. Приседание перед обратным прыжком с текста
        const u = clamp01((elapsed - 1980) / 110);
        const squash = Math.sin(u * Math.PI * 0.5);
        facing = -1;
        x = startX;
        y = onTextY + 1.5 * squash;
        scaleX = 1 + 0.14 * squash;
        scaleY = 1 - 0.16 * squash;
        shadowY = onTextY;
      } else if (elapsed < 2470) {
        // 8. Прыжок по параболе обратно на своё место
        const u = clamp01((elapsed - 2090) / 380);
        const arc = 4 * u * (1 - u);
        facing = -1;
        x = lerp(startX, 0, easeOutQuad(u));
        y = lerp(onTextY, 0, u) - jumpPeakLift * arc;
        rot = -14 * Math.sin(u * Math.PI);
        scaleX = 1 - 0.08 * arc;
        scaleY = 1 + 0.1 * arc;
        shadowY = lerp(onTextY, 0, u);
        shadowScale = 1 - 0.45 * arc;
        shadowAlpha = 0.28 - 0.16 * arc;
      } else {
        // 9. Приземление и разворот в исходное положение (направо)
        const u = clamp01((elapsed - 2470) / (TOTAL_DURATION_MS - 2470));
        const bounce = Math.sin(Math.min(1, u * 1.4) * Math.PI);
        facing = -Math.cos(easeInOutQuad(u) * Math.PI);
        x = 0;
        y = 1.5 * bounce - 3 * Math.sin(u * Math.PI) * (1 - u);
        scaleX = 1 + 0.12 * bounce;
        scaleY = 1 - 0.14 * bounce;
        shadowY = 0;
        shadowAlpha = 0.25 * (1 - u);
      }

      mover.style.transform = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0)`;
      sprite.style.transform = `scaleX(${(facing * scaleX).toFixed(3)}) scaleY(${scaleY.toFixed(3)}) rotate(${rot.toFixed(2)}deg)`;

      if (shadowRef.current) {
        shadowRef.current.style.transform = `translate3d(${x.toFixed(2)}px, ${shadowY.toFixed(2)}px, 0) scaleX(${shadowScale.toFixed(3)})`;
        shadowRef.current.style.opacity = `${shadowAlpha.toFixed(3)}`;
      }

      if (elapsed < TOTAL_DURATION_MS) {
        rafRef.current = requestAnimationFrame(frame);
      } else {
        rafRef.current = null;
        resetTransforms();
        setIsAnimating(false);
      }
    };

    rafRef.current = requestAnimationFrame(frame);
  };

  return (
    <button
      ref={buttonRef}
      type="button"
      className={`pig-trigger ${isAnimating ? 'is-animating' : ''}`}
      onClick={handleClick}
      aria-label="Свинья-копилка"
      title="Нажмите на копилку"
    >
      <span ref={shadowRef} className="pig-shadow" aria-hidden="true" />
      <span ref={moverRef} className="pig-mover">
        <span ref={spriteRef} className="pig-sprite">
          <PiggyBank size={20} />
        </span>
      </span>
    </button>
  );
}
