import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { useApp } from '../context/AppContext';

/**
 * Ensures that whenever the route changes or the user logs in/out,
 * the window scroll position is instantly reset to the very top (0, 0).
 */
export default function ScrollToTop() {
  const { pathname } = useLocation();
  const { hasChosenLang } = useApp();

  useEffect(() => {
    // Instant scroll to the absolute top of the page
    window.scrollTo({
      top: 0,
      left: 0,
      behavior: 'instant'
    });

    if (document.documentElement) {
      document.documentElement.scrollTop = 0;
    }
    if (document.body) {
      document.body.scrollTop = 0;
    }
  }, [pathname, hasChosenLang]);

  return null;
}
