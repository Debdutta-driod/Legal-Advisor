import React from 'react';

interface WatermarkOverlayProps {
  text: string;
}

export const WatermarkOverlay: React.FC<WatermarkOverlayProps> = ({ text }) => {
  const encoded = encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="200">
      <text x="10" y="110" transform="rotate(-24 210 100)"
            fill="rgba(148,163,184,0.08)" font-family="monospace" font-size="11">
        ${text.replace(/&/g, '&amp;').replace(/</g, '&lt;')}
      </text>
    </svg>`
  );

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-40"
      style={{
        backgroundImage: `url("data:image/svg+xml,${encoded}")`,
        backgroundRepeat: 'repeat',
      }}
    />
  );
};
