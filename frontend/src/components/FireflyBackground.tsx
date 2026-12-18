const PARTICLES = [
  { left: '8%', top: '18%', size: 3, dur: '11s', delay: '0s' },
  { left: '22%', top: '72%', size: 4, dur: '14s', delay: '2s' },
  { left: '38%', top: '28%', size: 2, dur: '9s', delay: '1s' },
  { left: '54%', top: '82%', size: 3, dur: '13s', delay: '3s' },
  { left: '68%', top: '20%', size: 4, dur: '12s', delay: '0.5s' },
  { left: '82%', top: '62%', size: 3, dur: '10s', delay: '4s' },
  { left: '91%', top: '34%', size: 2, dur: '15s', delay: '1.5s' },
];

export function FireflyBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 overflow-hidden z-0"
    >
      {/* Subtle ambient glow */}
      <div
        className="absolute -top-40 left-1/3 w-[520px] h-[520px] rounded-full opacity-[0.045] blur-3xl"
        style={{ background: 'radial-gradient(circle, #FEFE5B 0%, transparent 70%)' }}
      />
      <div
        className="absolute bottom-0 right-1/4 w-[420px] h-[420px] rounded-full opacity-[0.03] blur-3xl"
        style={{ background: 'radial-gradient(circle, #FEFE5B 0%, transparent 70%)' }}
      />

      {/* Subtle floating firefly particles */}
      {PARTICLES.map((p, idx) => (
        <span
          key={idx}
          className="rl-firefly absolute rounded-full bg-[#FEFE5B]"
          style={
            {
              left: p.left,
              top: p.top,
              width: `${p.size}px`,
              height: `${p.size}px`,
              boxShadow: '0 0 8px rgba(254, 254, 91, 0.55)',
              '--dur': p.dur,
              '--delay': p.delay,
            } as React.CSSProperties
          }
        />
      ))}
    </div>
  );
}
