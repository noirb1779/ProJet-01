import { useEffect, useRef, useState } from 'react';

/**
 * Liste déroulante qui s'ouvre au survol.
 * Les <select> natifs ne pouvant pas être ouverts par programme, le contrôle est
 * reconstruit avec le pattern ARIA listbox (souris + clavier).
 */
export default function FilterSelect({ id, label, value, options, onChange }) {
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const containerRef = useRef(null);
  const triggerRef = useRef(null);
  const skipFocusOpen = useRef(false);

  const focusTriggerWithoutOpen = () => {
    skipFocusOpen.current = true;
    triggerRef.current?.focus();
  };

  const selectedIndex = Math.max(
    0,
    options.findIndex((option) => option.value === value),
  );
  const selected = options[selectedIndex] || options[0];

  useEffect(() => {
    const onPointerDown = (event) => {
      if (!containerRef.current?.contains(event.target)) setOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('touchstart', onPointerDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('touchstart', onPointerDown);
    };
  }, []);

  useEffect(() => {
    if (open) setActiveIndex(selectedIndex);
  }, [open, selectedIndex]);

  useEffect(() => {
    const closeOthers = (event) => {
      if (event.detail !== id) setOpen(false);
    };
    window.addEventListener('filterselect:open', closeOthers);
    return () => window.removeEventListener('filterselect:open', closeOthers);
  }, [id]);

  const openMenu = () => {
    window.dispatchEvent(new CustomEvent('filterselect:open', { detail: id }));
    setOpen(true);
  };

  const choose = (option) => {
    onChange(option.value);
    setOpen(false);
    focusTriggerWithoutOpen();
  };

  const handleKeyDown = (event) => {
    if (event.key === 'Escape') {
      setOpen(false);
      focusTriggerWithoutOpen();
      return;
    }

    if (!open && ['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(event.key)) {
      event.preventDefault();
      openMenu();
      return;
    }

    if (!open) return;

    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveIndex((index) => (index + 1) % options.length);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveIndex((index) => (index - 1 + options.length) % options.length);
    } else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      choose(options[activeIndex]);
    }
  };

  const handleMouseLeave = () => {
    if (!containerRef.current?.contains(document.activeElement)) setOpen(false);
  };

  return (
    <div
      ref={containerRef}
      className={`filter-group filter-select${value ? ' is-filled' : ''}${open ? ' is-open' : ''}`}
      onMouseEnter={openMenu}
      onMouseLeave={handleMouseLeave}
      onKeyDown={handleKeyDown}
    >
      <label id={`${id}-label`} htmlFor={id}>
        {label}
      </label>

      <button
        ref={triggerRef}
        id={id}
        type="button"
        className="filter-select-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-labelledby={`${id}-label`}
        onClick={() => {
          if (open) setOpen(false);
          else openMenu();
        }}
        onFocus={() => {
          if (skipFocusOpen.current) {
            skipFocusOpen.current = false;
            return;
          }
          openMenu();
        }}
      >
        <span className="filter-select-value">{selected?.label}</span>
        <i className="fas fa-chevron-down filter-select-caret" aria-hidden="true" />
      </button>

      <div className="filter-select-menu">
        <ul className="filter-select-options" role="listbox" aria-labelledby={`${id}-label`}>
          {options.map((option, index) => (
            <li key={option.value} role="none">
              <button
                type="button"
                role="option"
                aria-selected={option.value === value}
                className={`filter-select-option${index === activeIndex ? ' is-active' : ''}${
                  option.value === value ? ' is-selected' : ''
                }`}
                onMouseEnter={() => setActiveIndex(index)}
                onClick={() => choose(option)}
              >
                <span>{option.label}</span>
                {option.value === value && <i className="fas fa-check" aria-hidden="true" />}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
