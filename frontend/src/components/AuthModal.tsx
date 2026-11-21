import { FormEvent, useCallback, useEffect, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { LogIn, UserPlus, X } from 'lucide-react';
import { apiClient } from '../api/client';
import type { Account } from '../types/api';

interface AuthModalProps {
  initialMode?: AuthMode;
  onClose: () => void;
  onSuccess: (account: Account) => void;
}

type AuthMode = 'login' | 'register';

function formatAuthError(err: unknown): string {
  const msg = err instanceof Error ? err.message : 'Ошибка запроса';
  if (msg.includes('email already registered')) {
    return 'Эта почта уже зарегистрирована. Попробуйте войти.';
  }
  if (msg.includes('invalid email or password')) {
    return 'Неверная почта или пароль.';
  }
  if (msg.includes('invalid email format')) {
    return 'Введите корректный адрес электронной почты.';
  }
  if (msg.includes('account already authenticated')) {
    return 'Вы уже вошли в аккаунт.';
  }
  return msg.replace(/^API \d+:\s*/, '');
}

export function AuthModal({ initialMode = 'login', onClose, onSuccess }: AuthModalProps) {
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [validationError, setValidationError] = useState<string | null>(null);
  const [isClosing, setIsClosing] = useState(false);

  const handleClose = useCallback(() => {
    if (isClosing) return;
    setIsClosing(true);
    window.setTimeout(onClose, 180);
  }, [isClosing, onClose]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') handleClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleClose]);

  const mutation = useMutation({
    mutationFn: async () => {
      if (mode === 'register') {
        return apiClient.register(email.trim(), password);
      }
      return apiClient.login(email.trim(), password);
    },
    onSuccess: (account) => {
      onSuccess(account);
      handleClose();
    },
  });

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    setValidationError(null);
    const trimmedEmail = email.trim();
    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      setValidationError('Введите корректный адрес электронной почты.');
      return;
    }
    if (mode === 'register' && password.length < 8) {
      setValidationError('Пароль должен содержать минимум 8 символов.');
      return;
    }
    if (mode === 'login' && password.length === 0) {
      setValidationError('Введите пароль.');
      return;
    }
    mutation.mutate();
  };

  const errorText =
    validationError ?? (mutation.error ? formatAuthError(mutation.error) : null);

  return (
    <div
      className={`modal-backdrop ${isClosing ? 'closing' : ''}`}
      onClick={handleClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className={`modal-panel auth-modal-panel ${isClosing ? 'closing' : ''}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <h2 className="modal-title">
              {mode === 'login' ? 'Вход в аккаунт' : 'Регистрация'}
            </h2>
            <p className="section-subtitle">
              {mode === 'login'
                ? 'Ваши карты и лимиты будут доступны с любого устройства.'
                : 'Создайте аккаунт, чтобы добавлять свои карты и отслеживать кэшбэк.'}
            </p>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={handleClose}
            aria-label="Закрыть"
          >
            <X size={20} />
          </button>
        </div>

        <div className="auth-mode-tabs" role="tablist">
          <button
            type="button"
            className={`auth-mode-tab ${mode === 'login' ? 'active' : ''}`}
            onClick={() => {
              setMode('login');
              setValidationError(null);
              mutation.reset();
            }}
          >
            <LogIn size={15} /> Вход
          </button>
          <button
            type="button"
            className={`auth-mode-tab ${mode === 'register' ? 'active' : ''}`}
            onClick={() => {
              setMode('register');
              setValidationError(null);
              mutation.reset();
            }}
          >
            <UserPlus size={15} /> Регистрация
          </button>
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="auth-field">
            <span className="field-label">Электронная почта</span>
            <input
              type="email"
              className="text-input"
              placeholder="name@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              autoFocus
            />
          </label>

          <label className="auth-field">
            <span className="field-label">Пароль</span>
            <input
              type="password"
              className="text-input"
              placeholder={
                mode === 'register' ? 'Минимум 8 символов' : 'Введите пароль'
              }
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={
                mode === 'register' ? 'new-password' : 'current-password'
              }
            />
          </label>

          {errorText && <div className="state-box state-error">{errorText}</div>}

          <div className="modal-actions">
            <button
              type="submit"
              className="btn btn-primary"
              disabled={mutation.isPending}
            >
              {mutation.isPending
                ? 'Подождите...'
                : mode === 'login'
                  ? 'Войти'
                  : 'Создать аккаунт'}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={handleClose}
            >
              Отмена
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
