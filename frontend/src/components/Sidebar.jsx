import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import {
  Home,
  ScanLine,
  Stethoscope,
  Sprout,
  CalendarDays,
  CloudSun,
  Landmark,
  MapPin,
  MessageSquare,
  Video,
  History,
  User,
  Settings,
  ChevronLeft,
  ChevronRight,
  Menu
} from 'lucide-react';
import './Sidebar.css';

export default function Sidebar() {
  const { t, farmerUser, displayFarmerName } = useApp();

  // Collapsible state (persisted in localStorage)
  const [isExpanded, setIsExpanded] = useState(() => {
    try {
      return localStorage.getItem('agriscan_sidebar_expanded') === 'true';
    } catch (_) {
      return false;
    }
  });

  // Floating tooltip state for collapsed mode (prevents ANY clipping by overflow)
  const [activeTooltip, setActiveTooltip] = useState(null);

  // Sync expanded state to document for global layout margin adjustment
  useEffect(() => {
    document.documentElement.setAttribute('data-sidebar-expanded', isExpanded ? 'true' : 'false');
    try {
      localStorage.setItem('agriscan_sidebar_expanded', isExpanded ? 'true' : 'false');
    } catch (_) {}
  }, [isExpanded]);

  const handleMouseEnter = (label, e) => {
    if (!isExpanded && e?.currentTarget) {
      const rect = e.currentTarget.getBoundingClientRect();
      setActiveTooltip({
        label,
        top: rect.top + rect.height / 2
      });
    }
  };

  const handleMouseLeave = () => {
    setActiveTooltip(null);
  };

  const toggleExpand = () => {
    setActiveTooltip(null);
    setIsExpanded((prev) => !prev);
  };

  // 11 Core Agricultural Feature Routes (Overview & Tour removed)
  const navItems = [
    {
      to: '/dashboard',
      label: t.nav_home || 'Home',
      icon: <Home size={20} strokeWidth={2} />,
      end: true
    },
    {
      to: '/scan',
      label: t.nav_scan || 'Scan Crop',
      icon: <ScanLine size={20} strokeWidth={2} />
    },
    {
      to: '/diagnose',
      label: t.nav_diagnose || 'Disease Diagnosis',
      icon: <Stethoscope size={20} strokeWidth={2} />
    },
    {
      to: '/crop-planner',
      label: t.nav_crop_planner || 'Crop Planner & Soil AI',
      icon: <Sprout size={20} strokeWidth={2} />
    },
    {
      to: '/calendar',
      label: t.nav_calendar || 'Growth Calendar & Fertilizer',
      icon: <CalendarDays size={20} strokeWidth={2} />
    },
    {
      to: '/updates',
      label: t.nav_updates || 'Weather & Climate Updates',
      icon: <CloudSun size={20} strokeWidth={2} />
    },
    {
      to: '/schemes',
      label: t.nav_schemes || 'Government Schemes & Subsidies',
      icon: <Landmark size={20} strokeWidth={2} />
    },
    {
      to: '/locate',
      label: t.nav_locate || 'Remedy Dealers & RSK Locations',
      icon: <MapPin size={20} strokeWidth={2} />
    },
    {
      to: '/chat',
      label: t.nav_chat || 'AI Agro-Doctor Consultation',
      icon: <MessageSquare size={20} strokeWidth={2} />
    },
    {
      to: '/video-call',
      label: t.live_video_call || 'Live AI Video Call',
      icon: <Video size={20} strokeWidth={2} />
    },
    {
      to: '/history',
      label: t.nav_history || 'Diagnosis History Records',
      icon: <History size={20} strokeWidth={2} />
    }
  ];

  // Bottom Pinned Group: Profile & Settings
  const bottomItems = [
    {
      to: '/profile',
      label: (displayFarmerName || farmerUser?.name)
        ? `${displayFarmerName || farmerUser.name} (${t.profile_tab || 'Profile'})`
        : (t.profile_tab || 'Farmer Profile'),
      icon: <User size={20} strokeWidth={2} />,
      className: 'sidebar-profile-link'
    },
    {
      to: '/settings',
      label: t.nav_settings || 'Application Settings',
      icon: <Settings size={20} strokeWidth={2} />,
      className: 'sidebar-settings-link'
    }
  ];

  return (
    <>
      <aside
        className={`app-sidebar ${isExpanded ? 'expanded' : 'collapsed'}`}
        aria-label="Main Application Navigation"
      >
        {/* Sidebar Header & Toggle */}
        <div className="sidebar-header-bar">
          <button
            type="button"
            className="sidebar-collapse-toggle-btn"
            onClick={toggleExpand}
            title={isExpanded ? (t.collapse_sidebar || 'Collapse Sidebar') : (t.expand_sidebar || 'Expand Sidebar')}
            aria-label={isExpanded ? 'Collapse Navigation' : 'Expand Navigation'}
          >
            {isExpanded ? (
              <>
                <ChevronLeft size={18} />
                <span className="toggle-label">{t.collapse_label || 'Collapse'}</span>
              </>
            ) : (
              <ChevronRight size={18} />
            )}
          </button>
        </div>

        <nav className="sidebar-nav-list">
          {/* Main 11 Feature Items (Scrollable when viewport height is small) */}
          <div className="sidebar-group-main">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
                aria-label={item.label}
                title={isExpanded ? item.label : undefined}
                onMouseEnter={(e) => handleMouseEnter(item.label, e)}
                onMouseLeave={handleMouseLeave}
              >
                <div className="sidebar-icon-wrapper">
                  {item.icon}
                </div>
                {isExpanded && (
                  <span className="sidebar-link-text">
                    {item.label}
                  </span>
                )}
              </NavLink>
            ))}
          </div>

          {/* Bottom Pinned Items: Profile & Settings */}
          <div className="sidebar-group-bottom">
            {bottomItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `sidebar-link ${item.className || ''} ${isActive ? 'active' : ''}`}
                aria-label={item.label}
                title={isExpanded ? item.label : undefined}
                onMouseEnter={(e) => handleMouseEnter(item.label, e)}
                onMouseLeave={handleMouseLeave}
              >
                <div className="sidebar-icon-wrapper">
                  {item.icon}
                </div>
                {isExpanded && (
                  <span className="sidebar-link-text">
                    {item.label}
                  </span>
                )}
              </NavLink>
            ))}
          </div>
        </nav>
      </aside>

      {/* Floating Popout Tooltip for Collapsed Rail (Fixed to Viewport to Guarantee Zero Clipping) */}
      {activeTooltip && !isExpanded && (
        <div
          className="sidebar-floating-tooltip"
          style={{ top: `${activeTooltip.top}px` }}
          role="tooltip"
          aria-hidden="true"
        >
          {activeTooltip.label}
        </div>
      )}
    </>
  );
}
