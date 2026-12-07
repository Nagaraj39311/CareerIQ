(() => {
  const canvas = document.querySelector("#authNetwork");
  const context = canvas?.getContext("2d");
  if (!canvas || !context) return;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let width = 0;
  let height = 0;
  let nodes = [];
  let particles = [];
  let frame = 0;
  let startTime = 0;
  let pixelRatio = 1;

  function resize() {
    const bounds = canvas.getBoundingClientRect();
    width = bounds.width;
    height = bounds.height;
    pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);

    const nodeCount = Math.max(20, Math.min(58, Math.round((width * height) / 26000)));
    const particleCount = Math.max(12, Math.min(28, Math.round((width * height) / 52000)));
    nodes = Array.from({ length: nodeCount }, () => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 7,
      vy: (Math.random() - 0.5) * 7,
      phase: Math.random() * Math.PI * 2,
    }));
    particles = Array.from({ length: particleCount }, () => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 9,
      vy: -4 - Math.random() * 8,
      radius: 0.7 + Math.random() * 1.2,
      alpha: 0.18 + Math.random() * 0.3,
    }));
    draw(0, false);
  }

  function draw(time, animate) {
    const elapsed = startTime ? (time - startTime) / 1000 : 0;
    const palette = getComputedStyle(document.documentElement);
    const lineColor = palette.getPropertyValue("--network-line").trim();
    const nodeColor = palette.getPropertyValue("--network-node").trim();
    const glowColor = palette.getPropertyValue("--network-glow").trim();
    const particleColor = palette.getPropertyValue("--network-particle").trim();
    context.clearRect(0, 0, width, height);

    const glow = context.createRadialGradient(width * 0.5, height * 0.48, 0, width * 0.5, height * 0.48, Math.max(width, height) * 0.65);
    glow.addColorStop(0, "rgba(37, 99, 235, 0.055)");
    glow.addColorStop(0.55, "rgba(99, 102, 241, 0.025)");
    glow.addColorStop(1, "rgba(7, 17, 31, 0)");
    context.fillStyle = glow;
    context.fillRect(0, 0, width, height);

    for (let i = 0; i < nodes.length; i += 1) {
      const node = nodes[i];
      if (animate) {
        node.x += node.vx / 60;
        node.y += node.vy / 60;
        if (node.x < -24 || node.x > width + 24) node.vx *= -1;
        if (node.y < -24 || node.y > height + 24) node.vy *= -1;
      }

      for (let j = i + 1; j < nodes.length; j += 1) {
        const other = nodes[j];
        const dx = node.x - other.x;
        const dy = node.y - other.y;
        const distance = Math.hypot(dx, dy);
        const connectionRange = Math.min(170, Math.max(105, width * 0.16));
        if (distance < connectionRange) {
          const proximity = 1 - distance / connectionRange;
          const shimmer = 0.76 + Math.sin(elapsed * 1.2 + i * 0.3 + j * 0.2) * 0.24;
          context.strokeStyle = `rgba(${lineColor}, ${proximity * 0.28 * shimmer})`;
          context.lineWidth = 0.65 + proximity * 0.35;
          context.beginPath();
          context.moveTo(node.x, node.y);
          context.lineTo(other.x, other.y);
          context.stroke();
        }
      }

      const pulse = 0.5 + Math.sin(elapsed * 1.1 + node.phase) * 0.5;
      const radius = 1.2 + pulse * 1.2;
      context.beginPath();
      context.fillStyle = `rgba(${nodeColor}, ${0.42 + pulse * 0.36})`;
      context.shadowColor = `rgba(${glowColor}, 0.8)`;
      context.shadowBlur = 5 + pulse * 7;
      context.arc(node.x, node.y, radius, 0, Math.PI * 2);
      context.fill();
      context.shadowBlur = 0;
    }

    for (const particle of particles) {
      if (animate) {
        particle.x += particle.vx / 60;
        particle.y += particle.vy / 60;
        if (particle.y < -8) {
          particle.y = height + 8;
          particle.x = Math.random() * width;
        }
        if (particle.x < -8) particle.x = width + 8;
        if (particle.x > width + 8) particle.x = -8;
      }
      context.beginPath();
      context.fillStyle = `rgba(${particleColor}, ${particle.alpha})`;
      context.arc(particle.x, particle.y, particle.radius, 0, Math.PI * 2);
      context.fill();
    }

    if (animate) frame = requestAnimationFrame(tick);
  }

  function tick(time) {
    if (!startTime) startTime = time;
    draw(time, true);
  }

  function stop() {
    cancelAnimationFrame(frame);
    frame = 0;
  }

  function start() {
    stop();
    if (reducedMotion.matches || document.hidden) {
      draw(0, false);
      return;
    }
    startTime = 0;
    frame = requestAnimationFrame(tick);
  }

  const resizeObserver = new ResizeObserver(resize);
  resizeObserver.observe(canvas);
  reducedMotion.addEventListener("change", start);
  document.addEventListener("visibilitychange", start);
  resize();
  start();
})();
