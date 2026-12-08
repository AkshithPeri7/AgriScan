import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import {
  fetchFarmerProfile,
  updateFarmerProfile,
  changeFarmerPassword
} from '../api/client';
import {
  User,
  Phone,
  Calendar,
  Lock,
  Eye,
  EyeOff,
  LogOut,
  Save,
  Check,
  AlertCircle,
  Sparkles,
  Layers,
  Droplets,
  Sprout,
  Shield,
  Activity,
  ArrowLeft,
  Globe,
  Mail,
  MapPin
} from 'lucide-react';
import { getCropDisplayName } from '../utils/cropNames';
import { getLocalizedFarmerName } from '../utils/farmerName';
import { getLocalizedState, getLocalizedDistrict } from '../utils/localizedData';
import './Profile.css';

const FARM_TAGS = [
  { category: 'Soil', key: 'farm_tag_0', label: 'Red Loamy Soil' },
  { category: 'Soil', key: 'farm_tag_1', label: 'Black Cotton Soil' },
  { category: 'Soil', key: 'farm_tag_2', label: 'Alluvial Soil' },
  { category: 'Soil', key: 'farm_tag_3', label: 'Sandy Loam' },
  { category: 'Water', key: 'farm_tag_4', label: 'Borewell Irrigation' },
  { category: 'Water', key: 'farm_tag_5', label: 'Drip System' },
  { category: 'Water', key: 'farm_tag_6', label: 'Canal Water' },
  { category: 'Water', key: 'farm_tag_7', label: 'Rainfed' },
  { category: 'Crops', key: 'farm_tag_8', label: 'Kharif: Rice & Maize' },
  { category: 'Crops', key: 'farm_tag_9', label: 'Rabi: Wheat & Potato' },
  { category: 'Crops', key: 'farm_tag_10', label: 'Zaid: Tomato & Chilli' }
];

export default function Profile() {
  const {
    t = {},
    farmerUser,
    displayFarmerName,
    farmerNameOverrides = {},
    setLocalizedNameOverride,
    updateFarmerProfileData,
    logoutFarmer,
    selectedCrop,
    chooseCrop,
    cropsCatalog = [],
    selectedLang,
    openAuthModal
  } = useApp();

  const navigate = useNavigate();
  const isGuest = !farmerUser || farmerUser.isGuest;

  // Tab State: 'details' | 'security'
  const [activeTab, setActiveTab] = useState('details');

  // Personal Profile Form States
  const [name, setName] = useState(farmerUser?.name || '');
  const [phone, setPhone] = useState(farmerUser?.phone || '');
  const [email, setEmail] = useState(farmerUser?.email || '');
  const [birthdate, setBirthdate] = useState(farmerUser?.birthdate || '');
  
  // Optional Farm Profile States
  const [primaryCrop, setPrimaryCrop] = useState(farmerUser?.primary_crop || selectedCrop || 'Tomato');
  const [stateLocation, setStateLocation] = useState(farmerUser?.state || '');
  const [districtLocation, setDistrictLocation] = useState(farmerUser?.district || '');
  const [irrigationType, setIrrigationType] = useState(farmerUser?.irrigation_type || '');
  const [farmDescription, setFarmDescription] = useState(farmerUser?.farm_description || '');
  const [scanCount, setScanCount] = useState(farmerUser?.total_scans_completed ?? farmerUser?.scan_count ?? 0);
  const [savedReportsCount, setSavedReportsCount] = useState(farmerUser?.saved_reports_count ?? farmerUser?.scan_count ?? 0);
  const [joinedDate, setJoinedDate] = useState('');

  // Password Change States
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  // Status & Feedback Messages
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [profileSuccessMsg, setProfileSuccessMsg] = useState(null);
  const [profileErrorMsg, setProfileErrorMsg] = useState(null);

  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [passwordSuccessMsg, setPasswordSuccessMsg] = useState(null);
  const [passwordErrorMsg, setPasswordErrorMsg] = useState(null);

  useEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  }, []);

  // Load Fresh Profile From Backend on Mount
  useEffect(() => {
    if (!isGuest && farmerUser?.id) {
      fetchFarmerProfile(farmerUser.id)
        .then((data) => {
          if (data) {
            setName(data.name || '');
            setPhone(data.phone || '');
            setEmail(data.email || '');
            setBirthdate(data.birthdate || '');
            setPrimaryCrop(data.primary_crop || selectedCrop || 'Tomato');
            setStateLocation(data.state || '');
            setDistrictLocation(data.district || '');
            setIrrigationType(data.irrigation_type || '');
            setFarmDescription(data.farm_description || '');
            setScanCount(data.total_scans_completed ?? data.scan_count ?? 0);
            setSavedReportsCount(data.saved_reports_count ?? data.scan_count ?? 0);
            if (data.created_at) {
              setJoinedDate(new Date(data.created_at).toLocaleDateString());
            }
            updateFarmerProfileData(data, { syncLanguage: false });
          }
        })
        .catch((err) => console.warn('Could not fetch fresh profile:', err));
    }
  }, [farmerUser?.id, isGuest]);

  // Insert a quick tag into the Farm Description Box
  const handleAddTagToDescription = (tagLabel) => {
    setFarmDescription((prev) => {
      const cleanPrev = prev.trim();
      if (!cleanPrev) return tagLabel;
      if (cleanPrev.includes(tagLabel)) return cleanPrev;
      return `${cleanPrev}, ${tagLabel}`;
    });
  };

  // Save Profile Handler (Optional farm parameters saved when farmer chooses)
  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setProfileSuccessMsg(null);
    setProfileErrorMsg(null);

    if (!name.trim()) {
      setProfileErrorMsg('Farmer name cannot be blank.');
      return;
    }

    setIsSavingProfile(true);

    try {
      if (farmerUser?.id) {
        const updated = await updateFarmerProfile(farmerUser.id, {
          name: name.trim(),
          phone: phone.trim(),
          email: email.trim() ? email.trim().toLowerCase() : null,
          birthdate: birthdate || null,
          farm_description: farmDescription.trim() || null,
          primary_crop: primaryCrop || null,
          state: stateLocation.trim() || null,
          district: districtLocation.trim() || null,
          irrigation_type: irrigationType || null,
          preferred_lang: selectedLang
        });
        updateFarmerProfileData(updated);
        if (primaryCrop && chooseCrop) {
          chooseCrop(primaryCrop);
        }
      } else {
        updateFarmerProfileData({
          name: name.trim(),
          phone: phone.trim(),
          email: email.trim() ? email.trim().toLowerCase() : null,
          birthdate: birthdate || null,
          farm_description: farmDescription.trim() || null,
          primary_crop: primaryCrop || null,
          state: stateLocation.trim() || null,
          district: districtLocation.trim() || null,
          irrigation_type: irrigationType || null
        });
        if (primaryCrop && chooseCrop) {
          chooseCrop(primaryCrop);
        }
      }
      setProfileSuccessMsg('Profile and farm details updated successfully!');
      setTimeout(() => setProfileSuccessMsg(null), 4000);
    } catch (err) {
      setProfileErrorMsg(err.message || 'Failed to update profile.');
    } finally {
      setIsSavingProfile(false);
    }
  };

  // Change Password Handler
  const handleChangePassword = async (e) => {
    e.preventDefault();
    setPasswordSuccessMsg(null);
    setPasswordErrorMsg(null);

    if (!currentPassword) {
      setPasswordErrorMsg('Please enter your current password.');
      return;
    }
    if (!newPassword || newPassword.length < 4) {
      setPasswordErrorMsg('New password must be at least 4 characters long.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordErrorMsg('New passwords do not match. Please re-enter.');
      return;
    }

    setIsChangingPassword(true);

    try {
      if (farmerUser?.id) {
        await changeFarmerPassword(farmerUser.id, currentPassword, newPassword);
        setPasswordSuccessMsg('Password changed successfully!');
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
        setTimeout(() => setPasswordSuccessMsg(null), 4000);
      } else {
        setPasswordErrorMsg('Cannot change password in guest mode.');
      }
    } catch (err) {
      setPasswordErrorMsg(err.message || 'Failed to change password.');
    } finally {
      setIsChangingPassword(false);
    }
  };

  return (
    <div className="profile-screen container">
      {/* Back button & Title */}
      <div className="profile-top-bar">
        <button className="profile-back-btn" onClick={() => navigate(-1)} title={t.back_btn || 'Back'}>
          <ArrowLeft size={18} />
          <span>{t.back_btn || 'Back'}</span>
        </button>
        <h2 className="profile-heading">{t.farmer_profile_heading || 'Farmer Profile & Field Details'}</h2>
      </div>

      {/* Guest Mode Notice & Account Upgrade Callout */}
      {isGuest && (
        <div className="guest-mode-callout card">
          <div className="guest-mode-icon">🌱</div>
          <div className="guest-mode-content">
            <h4>{t.using_guest_title || 'Using AgriScan as Guest'}</h4>
            <p>
              {t.using_guest_desc || 'Your field scans and custom tags are currently stored locally. Log in or create a free farmer account to securely sync your farm profile, enable encrypted cloud backups, and access customized soil prescriptions across devices.'}
            </p>
            <button
              type="button"
              className="btn-primary guest-login-btn"
              onClick={() => openAuthModal('login')}
            >
              <User size={15} />
              <span>{t.login_signup_cloud || 'Login or Sign Up for Free Farmer Cloud Sync'}</span>
            </button>
          </div>
        </div>
      )}

      {/* Hero Profile Overview Card */}
      <div className="profile-hero-card card">
        <div className="hero-farmer-info">
          <div className="hero-avatar">
            <span className="hero-avatar-emoji">👨‍🌾</span>
          </div>
          <div className="hero-details">
            <h3 className="hero-name">
              {getLocalizedFarmerName(name || farmerUser?.name || t.farmer_default_title || 'Farmer', selectedLang, farmerNameOverrides)}
            </h3>
            {farmerUser?.name && !isGuest && getLocalizedFarmerName(farmerUser.name, selectedLang, farmerNameOverrides) !== farmerUser.name && (
              <p className="hero-original-name" style={{ fontSize: '0.78rem', color: 'var(--ink-muted)', margin: '2px 0 4px 0' }}>
                {t.registered_account_name || 'Account Name'}: {farmerUser.name}
              </p>
            )}
            <p className="hero-phone">
              <Phone size={14} />
              <span>{phone || farmerUser?.phone || t.no_phone_registered || 'No phone registered'}</span>
            </p>
            {birthdate && (
              <p className="hero-birthdate">
                <Calendar size={14} />
                <span>{t.born_prefix || 'Born:'} {new Date(birthdate).toLocaleDateString(selectedLang, { month: 'short', day: 'numeric', year: 'numeric' })}</span>
              </p>
            )}
            <div className="hero-status-pills">
              <span className="badge-active-user">{t.registered_farmer || 'Registered Farmer'}</span>
              {joinedDate && <span className="badge-date">{t.member_since || 'Member since'} {joinedDate}</span>}
            </div>
          </div>
        </div>

        {/* Quick Stats Grid */}
        <div className="hero-stats-grid">
          <div className="hero-stat-box">
            <Activity size={18} className="text-leaf" />
            <div className="stat-meta">
              <span className="stat-number">{scanCount}</span>
              <span className="stat-label">{t.scans_completed || 'Total Scans Completed'}</span>
            </div>
          </div>

          <div
            className="hero-stat-box"
            onClick={() => navigate('/history')}
            role="button"
            tabIndex={0}
            title={t.nav_history || 'View Saved Reports in History'}
            style={{ cursor: 'pointer' }}
          >
            <Layers size={18} className="text-leaf" />
            <div className="stat-meta">
              <span className="stat-number">{savedReportsCount}</span>
              <span className="stat-label">{t.saved_reports || 'Saved Reports →'}</span>
            </div>
          </div>

          <div className="hero-stat-box">
            <Sprout size={18} className="text-gold" />
            <div className="stat-meta">
              <span className="stat-number">{getCropDisplayName(selectedCrop, selectedLang)}</span>
              <span className="stat-label">{t.active_field_crop || 'Active Field Crop'}</span>
            </div>
          </div>

          <div className="hero-stat-box">
            <Globe size={18} className="text-leaf" />
            <div className="stat-meta">
              <span className="stat-number">{selectedLang.toUpperCase()}</span>
              <span className="stat-label">{t.language_dialect || 'Language Dialect'}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation Segmented Tabs */}
      <div className="profile-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === 'details'}
          className={`profile-tab-btn ${activeTab === 'details' ? 'active' : ''}`}
          onClick={() => setActiveTab('details')}
        >
          <User size={16} />
          <span>{t.tab_profile_details || 'Profile & Farm Details'}</span>
        </button>

        {!isGuest ? (
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'security'}
            className={`profile-tab-btn ${activeTab === 'security' ? 'active' : ''}`}
            onClick={() => setActiveTab('security')}
          >
            <Lock size={16} />
            <span>{t.tab_change_password || 'Change Password'}</span>
          </button>
        ) : (
          <button
            type="button"
            role="tab"
            className="profile-tab-btn guest-lock-tab"
            onClick={() => openAuthModal('login')}
            title={t.tab_account_security_guest || 'Login to manage account security'}
          >
            <Lock size={16} />
            <span>{t.tab_account_security_guest || 'Account Security (Login Required)'}</span>
          </button>
        )}
      </div>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* TAB 1: EDIT PROFILE & FARM SOIL DESCRIPTION                  */}
      {/* ──────────────────────────────────────────────────────────── */}
      {activeTab === 'details' && (
        <form className="profile-form-section card" onSubmit={handleSaveProfile}>
          <div className="profile-section-header">
            <span className="profile-section-icon" aria-hidden="true">
              <User size={18} />
            </span>
            <div className="profile-section-header-text">
              <h4 className="profile-section-title">{t.personal_agricultural_profile || 'Personal & Agricultural Profile'}</h4>
              <p className="profile-section-sub">{t.personal_agricultural_desc || 'Keep your farmer credentials and field characteristics up to date'}</p>
            </div>
          </div>

          {profileSuccessMsg && (
            <div className="profile-alert success">
              <Check size={16} />
              <span>{profileSuccessMsg}</span>
            </div>
          )}

          {profileErrorMsg && (
            <div className="profile-alert error">
              <AlertCircle size={16} />
              <span>{profileErrorMsg}</span>
            </div>
          )}

          <div className="form-grid-2">
            <div className="input-field-group">
              <label className="field-label">
                <User size={14} />
                <span>{t.farmer_full_name || 'Farmer Full Name'}</span>
              </label>
              <input
                type="text"
                className="profile-input"
                placeholder="e.g. Ramesh Kumar"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>

            <div className="input-field-group">
              <label className="field-label">
                <Phone size={14} />
                <span>{t.mobile_number_label || '10-Digit Mobile Number'}</span>
              </label>
              <input
                type="tel"
                maxLength={10}
                className="profile-input"
                placeholder="e.g. 9876543210"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                required
              />
            </div>
          </div>

          {!isGuest && selectedLang !== 'en' && (
            <div className="input-field-group">
              <label className="field-label">
                <Sparkles size={14} />
                <span>{t.localized_display_name_label || 'Preferred Display Spelling'} ({selectedLang.toUpperCase()})</span>
              </label>
              <div className="translit-override-row">
                <input
                  type="text"
                  className="profile-input"
                  placeholder={getLocalizedFarmerName(name || farmerUser?.name || '', selectedLang)}
                  value={farmerNameOverrides?.[selectedLang] || ''}
                  onChange={(e) => setLocalizedNameOverride && setLocalizedNameOverride(selectedLang, e.target.value)}
                />
                {farmerNameOverrides?.[selectedLang] && (
                  <button
                    type="button"
                    className="profile-back-btn"
                    onClick={() => setLocalizedNameOverride && setLocalizedNameOverride(selectedLang, '')}
                    title="Reset automatic transliteration"
                  >
                    ↺
                  </button>
                )}
              </div>
            </div>
          )}

          <div className="form-grid-2">
            <div className="input-field-group">
              <label className="field-label">
                <Mail size={14} /> {t.email_optional || 'Email Address (Optional)'}
              </label>
              <input
                type="email"
                className="profile-input"
                placeholder="e.g. ramesh@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              <span className="field-hint">{t.email_hint || 'Used for account notifications & recovery'}</span>
            </div>

            <div className="input-field-group">
              <label className="field-label">
                <Calendar size={14} /> {t.birthdate_optional || 'Birthdate (Optional)'}
              </label>
              <input
                type="date"
                className="profile-input"
                value={birthdate}
                onChange={(e) => setBirthdate(e.target.value)}
              />
              <span className="field-hint">{t.birthdate_hint || 'Used for age-appropriate advisory & government scheme eligibility'}</span>
            </div>
          </div>

          {/* Section: Optional Farming Characteristics */}
          <div className="profile-section-divider">
            <span className="divider-text">{t.optional_farm_characteristics || 'Optional Farm Characteristics & Crop Focus'}</span>
          </div>

          <div className="form-grid-2">
            <div className="input-field-group">
              <label className="field-label">
                <Sprout size={14} /> {t.primary_crop_focus_optional || 'Primary Crop Focus (Optional)'}
              </label>
              <select
                className="profile-input"
                value={primaryCrop}
                onChange={(e) => setPrimaryCrop(e.target.value)}
              >
                {cropsCatalog.map((c) => (
                  <option key={c.id || c.name} value={c.name}>
                    {c.icon} {getCropDisplayName(c.name, selectedLang)} ({c.scientific})
                  </option>
                ))}
              </select>
              <span className="field-hint">{t.primary_crop_hint || 'Sets your preferred default crop across diagnostics & planner'}</span>
            </div>

            <div className="input-field-group">
              <label className="field-label">
                <Droplets size={14} /> {t.irrigation_availability_optional || 'Irrigation Availability (Optional)'}
              </label>
              <select
                className="profile-input"
                value={irrigationType}
                onChange={(e) => setIrrigationType(e.target.value)}
              >
                <option value="">{t.not_specified || 'Not Specified'}</option>
                <option value="Drip System">{t.drip_system || 'Drip Irrigation System'}</option>
                <option value="Borewell Irrigation">{t.borewell_irrigation || 'Borewell Irrigation'}</option>
                <option value="Canal Water">{t.canal_water || 'Canal / Surface Water'}</option>
                <option value="Rainfed">{t.rainfed || 'Rainfed (Monsoon Dependent)'}</option>
                <option value="Sprinkler System">{t.sprinkler_system || 'Sprinkler System'}</option>
              </select>
              <span className="field-hint">{t.irrigation_hint || 'Helps tailor drought risk & fertilizer dosage schedules'}</span>
            </div>
          </div>

          <div className="form-grid-2">
            <div className="input-field-group">
              <label className="field-label">
                <MapPin size={14} /> {t.state_optional || 'State (Optional)'}
              </label>
              <input
                type="text"
                className="profile-input"
                placeholder={getLocalizedState('Karnataka', selectedLang)}
                value={stateLocation}
                onChange={(e) => setStateLocation(e.target.value)}
              />
              {selectedLang !== 'en' && stateLocation && getLocalizedState(stateLocation, selectedLang) !== stateLocation && (
                <span className="field-hint">{getLocalizedState(stateLocation, selectedLang)}</span>
              )}
            </div>

            <div className="input-field-group">
              <label className="field-label">
                <MapPin size={14} /> {t.district_optional || 'District / Taluk (Optional)'}
              </label>
              <input
                type="text"
                className="profile-input"
                placeholder={`${getLocalizedDistrict('Mandya', selectedLang)} / ${getLocalizedDistrict('Bengaluru Rural', selectedLang)}`}
                value={districtLocation}
                onChange={(e) => setDistrictLocation(e.target.value)}
              />
              {selectedLang !== 'en' && districtLocation && getLocalizedDistrict(districtLocation, selectedLang) !== districtLocation && (
                <span className="field-hint">{getLocalizedDistrict(districtLocation, selectedLang)}</span>
              )}
            </div>
          </div>

          {/* Farm Soil, Seasonal Crops & Water Supply Description Box */}
          <div className="input-field-group">
            <label className="field-label">
              <Layers size={14} /> {t.farm_soil_desc_label || 'Farm Soil, Seasonal Crops & Water Supply Description'}
            </label>
            <textarea
              className="profile-textarea"
              rows={5}
              placeholder={t.farm_soil_desc_placeholder || "Describe your farm's soil characteristics (e.g. Red loamy, alluvial, black cotton soil), crop rotations across Kharif, Rabi, and Summer seasons, water supply/irrigation sources (borewell, canal, drip, rainwater harvesting), acreage, and field conditions..."}
              value={farmDescription}
              onChange={(e) => setFarmDescription(e.target.value)}
            />
            <span className="field-hint">
              {t.farm_soil_desc_hint || "This helps AgriScan's AI Doctor give highly customized organic & chemical treatment recommendations tailored to your soil pH and water availability."}
            </span>

            {/* Quick Tag Recommendations */}
            <div className="quick-tags-container">
              <span className="quick-tags-title">{t.click_to_add_tags || 'Click to add quick tags:'}</span>
              <div className="quick-tags-wrap">
                {FARM_TAGS.map((tag, idx) => {
                  const localizedTag = t[tag.key] || tag.label;
                  return (
                    <button
                      key={idx}
                      type="button"
                      className="tag-pill-btn"
                      onClick={() => handleAddTagToDescription(localizedTag)}
                    >
                      + {localizedTag}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="form-actions-row">
            <button type="submit" className="btn-primary save-btn" disabled={isSavingProfile}>
              <Save size={16} />
              <span>{isSavingProfile ? (t.saving_changes || 'Saving Changes...') : (t.save_profile_changes || 'Save Profile Changes')}</span>
            </button>
          </div>
        </form>
      )}

      {/* ──────────────────────────────────────────────────────────── */}
      {/* TAB 2: CHANGE PASSWORD                                       */}
      {/* ──────────────────────────────────────────────────────────── */}
      {activeTab === 'security' && (
        <form className="profile-form-section card" onSubmit={handleChangePassword}>
          <div className="profile-section-header">
            <span className="profile-section-icon" aria-hidden="true">
              <Lock size={18} />
            </span>
            <div className="profile-section-header-text">
              <h4 className="profile-section-title">{t.change_account_password || 'Change Account Password'}</h4>
              <p className="profile-section-sub">{t.change_account_password_sub || 'Update your password to keep your farmer profile secure'}</p>
            </div>
          </div>

          {passwordSuccessMsg && (
            <div className="profile-alert success">
              <Check size={16} />
              <span>{passwordSuccessMsg}</span>
            </div>
          )}

          {passwordErrorMsg && (
            <div className="profile-alert error">
              <AlertCircle size={16} />
              <span>{passwordErrorMsg}</span>
            </div>
          )}

          <div className="input-field-group">
            <label className="field-label">{t.current_password_label || 'Current Password'}</label>
            <div className="password-input-box">
              <input
                type={showCurrentPassword ? 'text' : 'password'}
                className="profile-input"
                placeholder={t.current_password_placeholder || 'Enter current password'}
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
              <button
                type="button"
                className="pwd-eye-btn"
                onClick={() => setShowCurrentPassword((prev) => !prev)}
                tabIndex={-1}
              >
                {showCurrentPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <div className="form-grid-2">
            <div className="input-field-group">
              <label className="field-label">{t.new_password_label || 'New Password'}</label>
              <div className="password-input-box">
                <input
                  type={showNewPassword ? 'text' : 'password'}
                  className="profile-input"
                  placeholder={t.new_password_placeholder || 'Minimum 4 characters'}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  className="pwd-eye-btn"
                  onClick={() => setShowNewPassword((prev) => !prev)}
                  tabIndex={-1}
                >
                  {showNewPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <div className="input-field-group">
              <label className="field-label">{t.confirm_new_password_label || 'Confirm New Password'}</label>
              <div className="password-input-box">
                <input
                  type={showConfirmPassword ? 'text' : 'password'}
                  className="profile-input"
                  placeholder={t.confirm_new_password_placeholder || 'Re-enter new password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  className="pwd-eye-btn"
                  onClick={() => setShowConfirmPassword((prev) => !prev)}
                  tabIndex={-1}
                >
                  {showConfirmPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>
          </div>

          <div className="form-actions-row">
            <button type="submit" className="btn-primary save-btn" disabled={isChangingPassword}>
              <Lock size={16} />
              <span>{isChangingPassword ? (t.updating_password || 'Updating Password...') : (t.update_password_btn || 'Update Password')}</span>
            </button>
          </div>
        </form>
      )}

      {/* Danger Zone: Log Out */}
      <div className="logout-card card">
        <div className="logout-info">
          <LogOut size={20} className="logout-icon text-rust" />
          <div>
            <h4 className="logout-title">{t.sign_out_title || 'Sign Out of AgriScan'}</h4>
            <p className="logout-sub">
              {t.sign_out_sub || 'Your profile and farm data remain securely saved in the database. Signing out will return you to the Language Gate.'}
            </p>
          </div>
        </div>
        <button
          type="button"
          className="btn-logout"
          onClick={() => {
            if (window.confirm(t.logout_confirm_full || 'Are you sure you want to log out of AgriScan?')) {
              navigate('/', { replace: true });
              logoutFarmer();
            }
          }}
        >
          <LogOut size={16} />
          <span>{t.logout_btn || 'Log Out'}</span>
        </button>
      </div>
    </div>
  );
}

