/**
 * HimigTube New Year 2027 — Lightweight Canvas Fireworks Engine
 * Features upward-launching rockets with spark trails, multi-ring starbursts,
 * glowing champagne gold / cyan / silver particles, and reduced-motion support.
 */
(function (global) {
    'use strict';

    const PALETTE = [
        '#f5c96b', // champagne gold
        '#ffe7a3', // bright gold
        '#5ce1e6', // cyan highlight
        '#e2e8f0', // silver
        '#60a5fa', // celebration blue
        '#ffffff', // pure sparkle
    ];

    function prefersReducedMotion() {
        return Boolean(
            global.matchMedia &&
            global.matchMedia('(prefers-reduced-motion: reduce)').matches
        );
    }

    function createFireworksController(canvas, options) {
        if (!canvas || !canvas.getContext) {
            return { start: function () {}, stop: function () {}, burst: function () {} };
        }

        const ctx = canvas.getContext('2d');
        const opts = Object.assign({
            durationMs: 12000,
            maxParticles: 240,
            burstIntervalMs: 620,
            fadeAlpha: 0.16,
            sparkleDensity: 1.25,
        }, options || {});

        let width = 0;
        let height = 0;
        let dpr = 1;
        let particles = [];
        let rockets = [];
        let rafId = null;
        let burstTimer = null;
        let stopTimer = null;
        let running = false;

        function resize() {
            dpr = Math.min(global.devicePixelRatio || 1, 2);
            const rect = canvas.getBoundingClientRect();
            width = rect.width || canvas.clientWidth || global.innerWidth || 800;
            height = rect.height || canvas.clientHeight || global.innerHeight || 600;
            canvas.width = Math.max(1, Math.floor(width * dpr));
            canvas.height = Math.max(1, Math.floor(height * dpr));
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        }

        function spawnBurst(x, y, count) {
            if (prefersReducedMotion()) {
                return;
            }
            if (!width || !height) resize();
            const targetX = typeof x === 'number' ? x : width * (0.14 + Math.random() * 0.72);
            const targetY = typeof y === 'number' ? y : height * (0.14 + Math.random() * 0.42);
            const burstCount = Math.min(count || 42, Math.max(20, Math.floor(38 * opts.sparkleDensity)));
            const baseColor = PALETTE[Math.floor(Math.random() * PALETTE.length)];
            const ringColor = PALETTE[Math.floor(Math.random() * PALETTE.length)];

            for (let i = 0; i < burstCount; i++) {
                if (particles.length >= opts.maxParticles) {
                    particles.shift();
                }
                const angle = (Math.PI * 2 * i) / burstCount + (Math.random() - 0.5) * 0.18;
                const isOuter = i % 2 === 0;
                const speed = isOuter ? (2.8 + Math.random() * 3.8) : (1.3 + Math.random() * 2.1);
                particles.push({
                    x: targetX,
                    y: targetY,
                    prevX: targetX,
                    prevY: targetY,
                    vx: Math.cos(angle) * speed,
                    vy: Math.sin(angle) * speed,
                    alpha: 1,
                    decay: 0.011 + Math.random() * 0.011,
                    size: isOuter ? (2.0 + Math.random() * 2.2) : (1.4 + Math.random() * 1.5),
                    color: isOuter ? baseColor : ringColor,
                });
            }
        }

        function launchRocket() {
            if (prefersReducedMotion()) return;
            if (!width || !height) resize();
            const startX = width * (0.15 + Math.random() * 0.7);
            const targetY = height * (0.14 + Math.random() * 0.36);
            rockets.push({
                x: startX,
                y: height + 10,
                vx: (Math.random() - 0.5) * 1.6,
                vy: -(7.5 + Math.random() * 3.2),
                targetY: targetY,
                color: PALETTE[Math.floor(Math.random() * PALETTE.length)],
            });
        }

        function drawFrame() {
            if (!running) return;
            if (!width || !height) resize();

            ctx.globalCompositeOperation = 'destination-out';
            ctx.fillStyle = 'rgba(0, 0, 0, ' + opts.fadeAlpha + ')';
            ctx.fillRect(0, 0, width, height);
            ctx.globalCompositeOperation = 'lighter';

            for (let r = rockets.length - 1; r >= 0; r--) {
                const rk = rockets[r];
                rk.x += rk.vx;
                rk.y += rk.vy;
                rk.vy += 0.06;

                ctx.globalAlpha = 0.95;
                ctx.fillStyle = rk.color;
                ctx.beginPath();
                ctx.arc(rk.x, rk.y, 2.6, 0, Math.PI * 2);
                ctx.fill();

                if (rk.y <= rk.targetY || rk.vy >= -1.2) {
                    spawnBurst(rk.x, rk.y, 44);
                    rockets.splice(r, 1);
                }
            }

            for (let i = particles.length - 1; i >= 0; i--) {
                const p = particles[i];
                p.prevX = p.x;
                p.prevY = p.y;
                p.x += p.vx;
                p.y += p.vy;
                p.vy += 0.042;
                p.vx *= 0.985;
                p.alpha -= p.decay;

                if (p.alpha <= 0.02) {
                    particles.splice(i, 1);
                    continue;
                }

                // Glowing spark trail
                ctx.globalAlpha = p.alpha * 0.72;
                ctx.strokeStyle = p.color;
                ctx.lineWidth = p.size * 0.9;
                ctx.beginPath();
                ctx.moveTo(p.prevX, p.prevY);
                ctx.lineTo(p.x, p.y);
                ctx.stroke();

                // Bright core
                ctx.globalAlpha = p.alpha;
                ctx.fillStyle = p.color;
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                ctx.fill();
            }

            ctx.globalAlpha = 1;

            if (particles.length > 0 || rockets.length > 0 || burstTimer !== null) {
                rafId = global.requestAnimationFrame(drawFrame);
            } else {
                running = false;
                ctx.clearRect(0, 0, width, height);
            }
        }

        function stop(clearImmediately) {
            if (burstTimer) {
                global.clearInterval(burstTimer);
                burstTimer = null;
            }
            if (stopTimer) {
                global.clearTimeout(stopTimer);
                stopTimer = null;
            }
            if (clearImmediately) {
                running = false;
                particles = [];
                rockets = [];
                if (rafId) {
                    global.cancelAnimationFrame(rafId);
                    rafId = null;
                }
                ctx.clearRect(0, 0, width, height);
            }
        }

        function start() {
            if (prefersReducedMotion()) {
                return;
            }
            stop(true);
            resize();
            running = true;

            spawnBurst(width * 0.22, height * 0.26, 48);
            spawnBurst(width * 0.78, height * 0.24, 48);
            spawnBurst(width * 0.50, height * 0.18, 52);
            launchRocket();
            launchRocket();

            burstTimer = global.setInterval(function () {
                if (global.document && global.document.hidden) return;
                launchRocket();
                if (Math.random() > 0.35) {
                    launchRocket();
                }
                if (Math.random() > 0.3) {
                    spawnBurst();
                }
            }, opts.burstIntervalMs);

            if (opts.durationMs > 0) {
                stopTimer = global.setTimeout(function () {
                    if (burstTimer) {
                        global.clearInterval(burstTimer);
                        burstTimer = null;
                    }
                }, opts.durationMs);
            }

            rafId = global.requestAnimationFrame(drawFrame);
        }

        global.addEventListener('resize', resize, { passive: true });

        return {
            start: start,
            stop: stop,
            burst: spawnBurst,
            resize: resize,
        };
    }

    global.HimigFireworks = {
        create: createFireworksController,
        prefersReducedMotion: prefersReducedMotion,
    };
})(window);
