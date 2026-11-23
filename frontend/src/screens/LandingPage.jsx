import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { ArrowRight, ScanLine, Sparkles, Activity, ShieldCheck, ChevronRight, Globe, LogIn, UserPlus } from 'lucide-react';
import './LandingPage.css';
import step1Gif from './assets/step-1-capture.gif';
import step2Gif from './assets/step-2-ai-analysis.gif';
import step3Gif from './assets/step-3-report.gif';
import step4Gif from './assets/step-4-treatment.gif';

const media = 'https://media.base44.com/images/public/6af1cc087f2c65fda1834e75/';
const crops = [
  ['Wheat Blight', 'Early Stage Care', '049dee1b4_generated_02dfb08c.png'],
  ['Corn Rust', 'Fungicide Advice', '86c67f080_generated_dad0efdb.png'],
  ['Tomato Leaf Spot', 'Pruning Techniques', '98d46c30b_generated_24aed2f9.png'],
  ['Soy Wilt', 'Soil Moisture Fix', 'e0f7c93a0_generated_e88bcfdc.png'],
  ['Potato Late Blight', 'Organic Spray Routine', 'ca6d1b8a0_generated_4a05681d.png'],
  ['Cotton Aphids', 'Pest Control Plan', '357ae8494_generated_f8074cea.png'],
];
const steps = [
  ['CAPTURE', "Snap a clear photo of your plant's leaves using the AgriScan app.", step1Gif],
  ['ANALYZE', 'Our AI compares your leaf against a database of known crop diseases.', step2Gif],
  ['REPORT', 'Receive an instant report with diagnosis and recommended actions.', step3Gif],
  ['TREAT', "Apply the suggested treatment to restore your crop's vitality.", step4Gif],
];

export default function LandingPage({ onStart }) {
  const navigate = useNavigate();
  const { t, selectedLang, openLanguageGate, farmerUser, isGuest } = useApp();
  const processRef = useRef(null);
  const [progress, setProgress] = useState(0);
  const active = Math.min(3, Math.floor(progress * 4));

  // Scroll position & Section in-view states for video scroll transitions
  const [scrollY, setScrollY] = useState(0);
  const [statementInView, setStatementInView] = useState(false);
  const [monitoringInView, setMonitoringInView] = useState(false);
  const [cropsInView, setCropsInView] = useState(false);

  const statementRef = useRef(null);
  const monitoringRef = useRef(null);
  const cropsRef = useRef(null);

  // Lucid Liquid Glass Segmented Pill Dock States (codeandchill.store/components/lucid)
  const navRef = useRef(null);
  const [activeTab, setActiveTab] = useState('crops');
  const [indicatorStyle, setIndicatorStyle] = useState({ opacity: 0 });
  const [hoverStyle, setHoverStyle] = useState({ opacity: 0 });
  const [isReady, setIsReady] = useState(false);

  // Measure and align the gliding lime indicator to the active link
  const updateActiveIndicator = () => {
    if (!navRef.current) return;
    const activeLink = navRef.current.querySelector('.agri-nav-link.active');
    if (activeLink) {
      const navRect = navRef.current.getBoundingClientRect();
      const linkRect = activeLink.getBoundingClientRect();
      const left = linkRect.left - navRect.left;
      const top = linkRect.top - navRect.top;
      const width = linkRect.width;
      const height = linkRect.height;

      setIndicatorStyle({
        transform: `translate3d(${left}px, ${top}px, 0)`,
        width: `${width}px`,
        height: `${height}px`,
        opacity: 1
      });
      setIsReady(true);
    }
  };

  useLayoutEffect(() => {
    updateActiveIndicator();
    const frame = requestAnimationFrame(updateActiveIndicator);
    const timer = setTimeout(updateActiveIndicator, 50);
    window.addEventListener('resize', updateActiveIndicator);
    return () => {
      cancelAnimationFrame(frame);
      clearTimeout(timer);
      window.removeEventListener('resize', updateActiveIndicator);
    };
  }, [activeTab, selectedLang]);

  // Smooth hover refraction pill
  const handleMouseEnterLink = (e) => {
    const target = e.currentTarget;
    if (!navRef.current || !target) return;
    if (target.classList.contains('active')) {
      setHoverStyle((prev) => ({ ...prev, opacity: 0 }));
      return;
    }
    const navRect = navRef.current.getBoundingClientRect();
    const linkRect = target.getBoundingClientRect();
    const left = linkRect.left - navRect.left;
    const top = linkRect.top - navRect.top;
    const width = linkRect.width;
    const height = linkRect.height;

    setHoverStyle({
      transform: `translate3d(${left}px, ${top}px, 0)`,
      width: `${width}px`,
      height: `${height}px`,
      opacity: 1
    });
  };

  const handleMouseLeaveNav = () => {
    setHoverStyle((prev) => ({ ...prev, opacity: 0 }));
  };

  // Instant tactile feedback on click with smooth scroll
  const handleTabClick = (e, tabId, hash) => {
    e.preventDefault();
    setActiveTab(tabId);
    const targetEl = document.querySelector(hash);
    if (targetEl) {
      targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    const target = e.currentTarget;
    if (!navRef.current || !target) return;
    const navRect = navRef.current.getBoundingClientRect();
    const linkRect = target.getBoundingClientRect();
    setIndicatorStyle({
      transform: `translate3d(${linkRect.left - navRect.left}px, ${linkRect.top - navRect.top}px, 0)`,
      width: `${linkRect.width}px`,
      height: `${linkRect.height}px`,
      opacity: 1
    });
    setHoverStyle((prev) => ({ ...prev, opacity: 0 }));
  };

  // Scroll spy to smoothly update active tab indicator as user explores
  useEffect(() => {
    const handleScroll = () => {
      const scrollPos = window.scrollY + 280;
      const processEl = document.getElementById('process');
      const cropsEl = document.getElementById('crops');
      const monitoringEl = document.getElementById('monitoring');

      if (processEl && scrollPos >= processEl.offsetTop) {
        setActiveTab('process');
      } else if (monitoringEl && scrollPos >= monitoringEl.offsetTop) {
        setActiveTab('monitoring');
      } else if (cropsEl && scrollPos >= cropsEl.offsetTop) {
        setActiveTab('crops');
      } else {
        setActiveTab('crops');
      }
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const steps = [
    [t.step_capture_title || 'CAPTURE', t.step_capture_desc || "Snap a clear photo of your plant's leaves using the AgriScan app.", step1Gif],
    [t.step_analyze_title || 'ANALYZE', t.step_analyze_desc || 'Our AI compares your leaf against a database of known crop diseases.', step2Gif],
    [t.step_report_title || 'REPORT', t.step_report_desc || 'Receive an instant report with diagnosis and recommended actions.', step3Gif],
    [t.step_treat_title || 'TREAT', t.step_treat_desc || "Apply the suggested treatment to restore your crop's vitality.", step4Gif],
  ];

  const handleFreeScanClick = (target = '/scan') => {
    if (onStart) {
      onStart(target);
      return;
    }
    if (farmerUser || isGuest) {
      navigate(target);
    } else {
      navigate(`/login?redirect=${encodeURIComponent(target)}`);
    }
  };

  // Always ensure Landing Page loads from the absolute topmost point (y=0)
  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    if (document.documentElement) document.documentElement.scrollTop = 0;
    if (document.body) document.body.scrollTop = 0;
  }, [selectedLang]);

  // Parallax Scroll Tracking for Hero & Sections
  useEffect(() => {
    let ticking = false;
    const onScroll = () => {
      if (!ticking) {
        window.requestAnimationFrame(() => {
          setScrollY(window.scrollY);
          ticking = false;
        });
        ticking = true;
      }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  // IntersectionObserver for staggered section reveal transitions (matching video)
  useEffect(() => {
    const observerOptions = { threshold: 0.15, rootMargin: '0px 0px -40px 0px' };
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          if (entry.target === statementRef.current) setStatementInView(true);
          if (entry.target === monitoringRef.current) setMonitoringInView(true);
          if (entry.target === cropsRef.current) setCropsInView(true);
        }
      });
    }, observerOptions);

    if (statementRef.current) observer.observe(statementRef.current);
    if (monitoringRef.current) observer.observe(monitoringRef.current);
    if (cropsRef.current) observer.observe(cropsRef.current);

    return () => observer.disconnect();
  }, []);

  // Smooth Horizontal Timeline Scroll Transition (matching video How AgriScan Works)
  useEffect(() => {
    let animFrame;
    const update = () => {
      const el = processRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const distance = el.offsetHeight - window.innerHeight;
      const rawProgress = Math.min(1, Math.max(0, -rect.top / Math.max(1, distance)));
      setProgress(rawProgress);
    };

    const handleScroll = () => {
      cancelAnimationFrame(animFrame);
      animFrame = requestAnimationFrame(update);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    update();
    return () => {
      cancelAnimationFrame(animFrame);
      window.removeEventListener('scroll', handleScroll);
    };
  }, []);

  const goToStep = (i) => {
    const el = processRef.current;
    if (!el) return;
    const start = window.scrollY + el.getBoundingClientRect().top;
    const travel = el.offsetHeight - window.innerHeight;
    window.scrollTo({ top: start + travel * (i / 3), behavior: 'smooth' });
  };

  return (
    <main className="agri-landing" id="landing-top">
      {/* 1. Hero Section with Halvo Floating Glass Dock & Radiant Pill Buttons */}
      <section className="agri-hero">
        <div
          className="agri-hero-image"
          style={{
            transform: `translate3d(0, ${Math.min(220, scrollY * 0.3)}px, 0) scale(${1 + Math.min(0.08, scrollY * 0.00025)})`,
            opacity: Math.max(0.18, 0.65 - scrollY * 0.0007)
          }}
        />
        <nav className="agri-landing-nav">
          <a className="agri-brand" href="#landing-top">
            <span className="agri-brand-mark"><ScanLine size={17} /></span>
            <span className="brand-title">AgriScan</span>
          </a>
          {/* Desktop Navigation Links (Lucid Liquid Glass Segmented Pill Dock) */}
          <nav
            ref={navRef}
            className={`agri-nav-links lucid-dock ${isReady ? 'is-ready' : ''}`}
            aria-label="Landing Navigation"
            onMouseLeave={handleMouseLeaveNav}
          >
            {/* 1. Fluid Gliding Lime Indicator (Signature Lucid Transition) */}
            <div className="lucid-indicator" style={indicatorStyle} aria-hidden="true" />

            {/* 2. Fluid Frosted Hover Refraction Pill */}
            <div className="lucid-hover-pill" style={hoverStyle} aria-hidden="true" />

            {/* 3. Segmented Navigation Links */}
            <a
              href="#crops"
              className={`agri-nav-link ${activeTab === 'crops' ? 'active' : ''}`}
              onClick={(e) => handleTabClick(e, 'crops', '#crops')}
              onMouseEnter={handleMouseEnterLink}
            >
              <span>{t.landing_nav_crops || 'Crops'}</span>
            </a>
            <a
              href="#monitoring"
              className={`agri-nav-link ${activeTab === 'monitoring' ? 'active' : ''}`}
              onClick={(e) => handleTabClick(e, 'monitoring', '#monitoring')}
              onMouseEnter={handleMouseEnterLink}
            >
              <span>{t.landing_nav_health || 'Health'}</span>
            </a>
            <a
              href="#process"
              className={`agri-nav-link ${activeTab === 'process' ? 'active' : ''}`}
              onClick={(e) => handleTabClick(e, 'process', '#process')}
              onMouseEnter={handleMouseEnterLink}
            >
              <span>{t.landing_nav_ai_insights || 'AI Insights'}</span>
            </a>
          </nav>
          <div className="agri-nav-actions">
            <button
              type="button"
              className="agri-lang-pill-btn"
              onClick={() => openLanguageGate('/')}
              title="Change Language"
            >
              <Globe size={14} />
              <span>{selectedLang?.toUpperCase() || 'EN'}</span>
            </button>
            {farmerUser ? (
              <button
                type="button"
                className="agri-nav-btn agri-nav-signin-btn"
                onClick={() => {
                  window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
                  navigate('/dashboard');
                }}
                title="Go to Dashboard"
              >
                <span>{farmerUser.isGuest ? '🌾 Dashboard →' : `👨‍🌾 ${farmerUser.name} →`}</span>
              </button>
            ) : (
              <>
                <button
                  type="button"
                  className="agri-nav-btn agri-nav-login-btn"
                  onClick={() => {
                    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
                    navigate('/login?mode=login');
                  }}
                  title={t.nav_login || 'Login'}
                >
                  <LogIn size={14} />
                  <span>{t.nav_login || 'Login'}</span>
                </button>
                <button
                  type="button"
                  className="agri-nav-btn agri-nav-signin-btn"
                  onClick={() => {
                    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
                    navigate('/login?mode=signup');
                  }}
                  title={t.nav_signup || 'Sign Up'}
                >
                  <UserPlus size={14} />
                  <span>{t.nav_signup || 'Sign Up'}</span>
                </button>
              </>
            )}
          </div>
        </nav>

        <div
          className="agri-hero-title"
          style={{
            transform: `translate3d(0, ${Math.min(80, scrollY * 0.18)}px, 0)`,
            opacity: Math.max(0, 1 - scrollY * 0.0022)
          }}
        >
          <span>{t.leaf_ai_left || 'LEAF'}</span>
          <i />
          <span>{t.leaf_ai_right || 'AI'}</span>
        </div>

        <div
          className="agri-hero-center"
          style={{
            transform: `translate3d(0, ${Math.min(60, scrollY * 0.12)}px, 0)`,
            opacity: Math.max(0, 1 - scrollY * 0.0025)
          }}
        >
          <span className="agri-orbit-label">
            <Sparkles size={13} />
            <span>{t.crop_analysis || 'CROP ANALYSIS'}</span>
          </span>
          <h1>{t.precision_farming || 'Precision Farming'}</h1>
          <span className="agri-diagnostic">
            <span className="agri-live-dot" />
            <span>{t.ai_diagnostics || 'AI DIAGNOSTICS'}</span>
          </span>
        </div>

        <div className="agri-hero-bottom">
          <div className="agri-hero-stat-pill">
            <span className="agri-stat-glow-dot">✦</span>
            <span>{t.smart_fields_sub || 'Smart Fields • Identify plant health issues in seconds.'}</span>
          </div>
          <a className="agri-hero-history-pill" href="#monitoring">
            {t.view_health_history || 'View Health History'}
          </a>
          <div className="agri-scan-action">
            <img src={media + 'e48304761_generated_e3d31e70.jpg'} alt="Greenhouse crops" />
            <button onClick={() => handleFreeScanClick('/scan')}>
              <span>{t.scan_new_crop_now || 'Scan New Crop Now'}</span>
              <ArrowRight size={15} />
            </button>
          </div>
        </div>
      </section>

      {/* 2. Statement Section — Frosted Glass Container with Halvo Ambient Glow */}
      <section className={`agri-statement ${statementInView ? 'in-view' : ''}`} ref={statementRef}>
        <div className="agri-statement-card">
          <div className="agri-statement-badge">
            <Sparkles size={13} />
            <span>{t.ai_precision_agronomy || 'AI PRECISION AGRONOMY'}</span>
          </div>
          <p>
            {t.statement_body || 'Use our advanced computer vision technology to detect blight, rust, and pests. Keep your farm healthy with data-driven insights.'} <span className="agri-statement-emojis">🌱 🌾</span>
          </p>
          <div className="agri-proof-row">
            <span><Sparkles size={13} /> {t.statement_proof_1 || 'Analysis results in under 5 seconds'}</span>
            <span><ShieldCheck size={14} /> {t.statement_proof_2 || 'Available for live consultation 24/7'}</span>
            <span><Activity size={14} /> {t.statement_proof_3 || 'Cataloging over 500+ distinct plant diseases'}</span>
          </div>
          <a className="agri-statement-cta-pill" href="#process">
            <span>{t.see_how_works || 'See How Scanning Works'}</span>
            <ChevronRight size={15} />
          </a>
        </div>
      </section>

      {/* 3. Crops Catalog Grid (SUPPORTED SPECIES — placed above Health) */}
      <section className={`agri-crops-section ${cropsInView ? 'in-view' : ''}`} id="crops" ref={cropsRef}>
        <div className="agri-crops-header">
          <span className="agri-section-tag">{t.supported_species || 'SUPPORTED SPECIES'}</span>
          <h2>{t.diagnose_across_crops || 'Diagnose Across Major Commercial Crops'}</h2>
        </div>
        <div className="agri-crop-grid">
          {crops.map(([name, sub, img], idx) => (
            <article className="agri-crop-card" key={name} style={{ '--i': idx }}>
              <div className="agri-crop-image-wrap">
                <img src={media + img} alt={name} />
              </div>
              <div className="agri-crop-card-info">
                <h3>{name}</h3>
                <span className="agri-crop-pill">{sub}</span>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* 4. Field Monitoring Section (Health & Expert Telemedicine) */}
      <section className={`agri-monitoring ${monitoringInView ? 'in-view' : ''}`} id="monitoring" ref={monitoringRef}>
        <div className="agri-monitoring-copy">
          <div>
            <div className="agri-section-tag">
              <span className="agri-live-pulse-dot" />
              <span>{t.live_telemedicine || 'LIVE TELEMEDICINE'}</span>
            </div>
            <h2>{t.realtime_monitoring || 'Real-time Field Monitoring'}</h2>
          </div>
          <p>
            {t.monitoring_desc || 'Connect with our agronomists via live video for immediate guidance on disease management, soil nutrition, and effective organic treatment plans for your crops.'}
          </p>
          <button className="agri-monitoring-btn" onClick={() => handleFreeScanClick('/chat')}>
            <span>{t.book_consultation || 'BOOK EXPERT CONSULTATION'}</span>
            <ArrowRight size={15} />
          </button>
        </div>
        <div className="agri-floating-photos">
          <img src={media + '049dee1b4_generated_02dfb08c.png'} alt="Crop health" />
          <img src={media + '86c67f080_generated_dad0efdb.png'} alt="Leaf disease" />
          <img src={media + '98d46c30b_generated_24aed2f9.png'} alt="Plant diagnosis" />
          <img src={media + '357ae8494_generated_f8074cea.png'} alt="Field monitoring" />
        </div>
      </section>

      {/* 5. Process Section — Halvo Sticky Frosted Panel with Luminous Step Line */}
      <section className="agri-process-section" id="process" ref={processRef}>
        <div className="agri-process-sticky">
          <div className="agri-process-card">
            <div className="agri-process-heading">
              <div>
                <p className="agri-process-pill">{t.how_it_works_badge || 'HOW IT WORKS'}</p>
                <h2>{t.how_it_works_title || 'How AgriScan Works'}</h2>
              </div>
              <span>
                {t.how_it_works_desc ||
                  'A simple four-step process to ensure your crops stay healthy from germination to harvest using our smart mobile scanning technology.'}
              </span>
            </div>
            <div className="agri-step-window">
              <div className="agri-step-track" style={{ transform: `translateX(-${progress * 75}%)` }}>
                {steps.map(([tag, desc, gif], i) => (
                  <article className="agri-step-slide" key={tag}>
                    <img className="agri-step-visual" src={gif} alt={`${tag.toLowerCase()} process animation`} />
                    <span className="agri-step-connector" aria-hidden="true" />
                    <div className="agri-step-copy">
                      <div className="agri-step-number">
                        {t.step_label || 'STEP'} {i + 1}
                      </div>
                      <div className="agri-step-detail">
                        <span className="agri-step-tag">{tag}</span>
                        <p>{desc}</p>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </div>
            <div className="agri-step-progress">
              <div className="agri-progress-line">
                <span style={{ width: `${Math.max(0, progress * 100)}%` }} />
              </div>
              {steps.map((s, i) => (
                <button
                  key={s[0]}
                  aria-label={`${t.step_label || 'Step'} ${i + 1}`}
                  onClick={() => goToStep(i)}
                  className={`agri-progress-dot-btn ${i === active ? 'active' : ''}`}
                >
                  <i />
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Platform Architecture & Infrastructure Stats Strip (Gemma 3 AI Model, 13 Languages, 1,200+ RSKs & KVKs) */}
      <section className="agri-landing-stats-section">
        <div className="agri-landing-stats-container">
          <div className="agri-landing-stat-card">
            <div className="agri-stat-icon-bubble leaf-glow">
              <Activity size={22} />
            </div>
            <div className="agri-stat-content">
              <span className="agri-stat-value">Gemma 3</span>
              <span className="agri-stat-label">{t.stat_model_engine || 'Vision AI Model'}</span>
            </div>
          </div>

          <div className="agri-landing-stat-divider" />

          <div className="agri-landing-stat-card">
            <div className="agri-stat-icon-bubble gold-glow">
              <Globe size={22} />
            </div>
            <div className="agri-stat-content">
              <span className="agri-stat-value">13</span>
              <span className="agri-stat-label">{t.stat_languages_label || 'Indian Languages'}</span>
            </div>
          </div>

          <div className="agri-landing-stat-divider" />

          <div className="agri-landing-stat-card">
            <div className="agri-stat-icon-bubble rust-glow">
              <ShieldCheck size={22} />
            </div>
            <div className="agri-stat-content">
              <span className="agri-stat-value">1,200+</span>
              <span className="agri-stat-label">{t.stat_centers_label || 'RSKs & KVKs'}</span>
            </div>
          </div>
        </div>
      </section>

      {/* 6. Footer — Frosted Dark Dock */}
      <footer className="agri-landing-footer">
        <div className="agri-footer-brand">
          <span className="agri-brand-mark-mini"><ScanLine size={14} /></span>
          <span>© 2026 AgriScan</span>
        </div>
        <span>{t.footer_tagline || 'Precision farming. Healthier harvests.'}</span>
        <a className="agri-footer-link-pill" href="#landing-top">
          {t.footer_back_to_top || 'Back to top ↑'}
        </a>
      </footer>
    </main>
  );
}
