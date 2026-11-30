import React, { useEffect } from "react";

type AvatarMood = "idle" | "listening" | "speaking" | "celebrating";

const AVATAR_IDLE = "/student_avatar.jpg";
const AVATAR_SPEAKING = "/student_avatar_speaking.jpg";
const AVATAR_LISTENING = "/student_avatar_listening.jpg";

export const StudentAvatar: React.FC<{ mood: AvatarMood }> = ({ mood }) => {
  // Preload all expression frames once so mood transitions have zero flicker
  useEffect(() => {
    [AVATAR_IDLE, AVATAR_SPEAKING, AVATAR_LISTENING].forEach((src) => {
      const img = new Image();
      img.src = src;
    });
  }, []);

  const activeSrc =
    mood === "listening"
      ? AVATAR_LISTENING
      : mood === "speaking" || mood === "celebrating"
      ? AVATAR_SPEAKING
      : AVATAR_IDLE;

  return (
    <div
      className={`avatar-frame ${mood}`}
      role="img"
      aria-label={`Vani student avatar (${mood})`}
    >
      <img src={activeSrc} alt="VidhyaVani student companion" className="avatar-img" />

      {mood === "listening" && (
        <>
          <span className="avatar-ring" />
          <span className="avatar-ring ring2" />
          <span className="avatar-soundwave left">
            <span /><span /><span /><span />
          </span>
          <span className="avatar-soundwave right">
            <span /><span /><span /><span />
          </span>
          <span className="avatar-badge listening">👂 Listening…</span>
        </>
      )}

      {mood === "speaking" && (
        <>
          <span className="avatar-ring speaking" />
          <span className="avatar-soundwave right speaking">
            <span /><span /><span /><span />
          </span>
          <span className="avatar-badge speaking">🔊 Speaking…</span>
        </>
      )}

      {mood === "celebrating" && <span className="avatar-sparkle">✨🎉✨</span>}
    </div>
  );
};
