import { useEffect } from 'react';

/**
 * Révèle les éléments `.reveal` au fur et à mesure du scroll.
 * Observe aussi les ajouts dynamiques (listes d'offres, posts, etc.).
 */
export function useScrollReveal(containerRef, dependency) {
  useEffect(() => {
    const root = containerRef.current;
    if (!root) return undefined;

    const observer =
      'IntersectionObserver' in window
        ? new IntersectionObserver(
            (entries) => {
              entries.forEach((entry) => {
                if (!entry.isIntersecting) return;
                entry.target.classList.add('reveal-visible');
                observer.unobserve(entry.target);
              });
            },
            { threshold: 0.08, rootMargin: '0px 0px -40px 0px' },
          )
        : null;

    const prepare = (element) => {
      if (!element.dataset.revealReady) {
        element.dataset.revealReady = 'true';
        if (!element.style.getPropertyValue('--reveal-delay')) {
          const index = Array.from(element.parentElement?.children || []).indexOf(element);
          element.style.setProperty('--reveal-delay', `${Math.min(Math.max(index, 0), 5) * 70}ms`);
        }
      }
      if (observer) observer.observe(element);
      else element.classList.add('reveal-visible');
    };

    const scan = () => {
      root.querySelectorAll('.reveal:not(.reveal-visible)').forEach(prepare);
    };

    scan();
    const mutations = new MutationObserver(scan);
    mutations.observe(root, { childList: true, subtree: true });

    return () => {
      observer?.disconnect();
      mutations.disconnect();
    };
  }, [containerRef, dependency]);
}
