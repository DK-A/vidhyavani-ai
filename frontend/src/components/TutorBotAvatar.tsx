import React from "react";

export const TutorBotAvatar: React.FC<{ speaking: boolean }> = ({ speaking }) => {
  return (
    <svg
      className={`bot-svg ${speaking ? "speaking" : ""}`}
      viewBox="0 0 64 64"
      width="46"
      height="46"
      role="img"
      aria-label="Vani tutor avatar"
    >
      <circle cx="32" cy="32" r="28" fill="#E0F2FE" stroke="#0D5C46" strokeWidth="2.5" />
      {/* Headphones */}
      <path d="M12 32 C12 18 52 18 52 32" fill="none" stroke="#0F172A" strokeWidth="4" strokeLinecap="round" />
      <rect x="8" y="27" width="7" height="13" rx="3" fill="#0D5C46" />
      <rect x="49" y="27" width="7" height="13" rx="3" fill="#0D5C46" />
      {/* Face */}
      <rect x="17" y="22" width="30" height="24" rx="10" fill="#FFFFFF" stroke="#0D5C46" strokeWidth="2" />
      <circle cx="26" cy="32" r="2.6" fill="#0F172A" />
      <circle cx="38" cy="32" r="2.6" fill="#0F172A" />
      {/* Animated speaking mouth */}
      {speaking ? (
        <ellipse className="bot-mouth" cx="32" cy="40" rx="5" ry="3.5" fill="#0D5C46" />
      ) : (
        <path d="M27 39 Q32 43 37 39" fill="none" stroke="#0D5C46" strokeWidth="2.2" strokeLinecap="round" />
      )}
    </svg>
  );
};
