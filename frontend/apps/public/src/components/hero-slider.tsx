'use client';

/**
 * HeroSlider — public site hero.
 * Specification: frontend.txt R5.5 (keyboard), R5.7 (44px targets),
 * R10.10 (reduced motion). The reference public site's hero: full-bleed
 * slides over a headline block, with drawn chevron controls and dots.
 *
 * The first slide is rendered visible on the server, so the hero is complete
 * before hydration and the LCP element never waits on JavaScript (R9.1).
 */

import { useCallback, useEffect, useRef, useState } from 'react';

import { Icon } from '@nou/ui/src/components/icon';

export type HeroSlide = {
  kicker: string;
  title: string;
  body: string;
  primary: { href: string; label: string };
  secondary: { href: string; label: string };
};

const ROTATE_MS = 7000;

export function HeroSlider({ slides }: { slides: HeroSlide[] }) {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const regionRef = useRef<HTMLElement | null>(null);

  const go = useCallback(
    (next: number) => {
      const total = slides.length;
      setIndex(((next % total) + total) % total);
    },
    [slides.length],
  );

  useEffect(() => {
    if (paused || slides.length < 2) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const timer = window.setInterval(() => setIndex((i) => (i + 1) % slides.length), ROTATE_MS);
    return () => window.clearInterval(timer);
  }, [paused, slides.length]);

  return (
    <section
      className="hero-slider"
      aria-roledescription="carousel"
      aria-label="Platform highlights"
      ref={regionRef}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocusCapture={() => setPaused(true)}
      onBlurCapture={() => setPaused(false)}
    >
      <div className="hero-slider__track">
        {slides.map((slide, i) => (
          <article
            key={slide.title}
            className="hero-slide"
            data-active={i === index ? 'true' : 'false'}
            aria-hidden={i === index ? undefined : 'true'}
            aria-roledescription="slide"
            aria-label={`${i + 1} of ${slides.length}`}
          >
            <div className="container">
              <div className="hero-slide__content">
                <span className="hero-kicker">{slide.kicker}</span>
                <h2>{slide.title}</h2>
                <p>{slide.body}</p>
                <div className="hero-slide__actions">
                  <a className="btn btn--primary" href={slide.primary.href} tabIndex={i === index ? undefined : -1}>
                    {slide.primary.label}
                  </a>
                  <a className="btn btn--secondary" href={slide.secondary.href} tabIndex={i === index ? undefined : -1}>
                    {slide.secondary.label}
                  </a>
                </div>
              </div>
            </div>
          </article>
        ))}
      </div>

      <button
        type="button"
        className="slider-nav slider-nav--prev"
        aria-label="Previous slide"
        onClick={() => go(index - 1)}
      >
        <Icon name="chevron-left" size={18} />
      </button>
      <button
        type="button"
        className="slider-nav slider-nav--next"
        aria-label="Next slide"
        onClick={() => go(index + 1)}
      >
        <Icon name="chevron-right" size={18} />
      </button>

      <div className="slider-dots" role="tablist" aria-label="Choose a slide">
        {slides.map((slide, i) => (
          <button
            key={slide.title}
            type="button"
            role="tab"
            className="slider-dot"
            data-active={i === index ? 'true' : 'false'}
            aria-selected={i === index}
            aria-label={`Slide ${i + 1}`}
            onClick={() => go(i)}
          />
        ))}
      </div>
    </section>
  );
}
