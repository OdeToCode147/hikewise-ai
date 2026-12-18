import { useEffect, useRef, useState } from "react";

/** True when the visitor's device asks for less motion. */
function prefersCalm() {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? true;
}

/** Counts from 0 up to a number, fast at first and then slowing down. */
export function useCountUp(target, milliseconds = 900) {
  const [value, setValue] = useState(() => (prefersCalm() ? target : 0));

  useEffect(() => {
    if (prefersCalm()) {
      setValue(target);
      return;
    }
    let frame;
    let began;
    function step(now) {
      began ??= now;
      const progress = Math.min(1, (now - began) / milliseconds);
      setValue(target * (1 - (1 - progress) ** 3));
      if (progress < 1) frame = requestAnimationFrame(step);
    }
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target, milliseconds]);

  return value;
}

/** Says when something has been scrolled into view, so it can animate then. */
export function useSeen() {
  const ref = useRef(null);
  const [seen, setSeen] = useState(() => !("IntersectionObserver" in window));

  useEffect(() => {
    if (seen) return;
    const observer = new IntersectionObserver(
      ([entry]) => entry.isIntersecting && setSeen(true),
      { threshold: 0.2 },
    );
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [seen]);

  return [ref, seen ? "seen" : "unseen"];
}

/** Shows fires one at a time, oldest first. `fires` is newest first. */
export function useReplay(fires, onShow) {
  const [step, setStep] = useState(null);

  useEffect(() => {
    if (step === null) return;
    if (step >= fires.length) {
      setStep(null);
      onShow(null);
      return;
    }
    onShow(fires[fires.length - 1 - step].id);
    // Some walks have 35 fires, so a long history plays faster.
    const pause = Math.max(500, Math.min(1600, 15000 / fires.length));
    const timer = setTimeout(() => setStep(step + 1), pause);
    return () => clearTimeout(timer);
  }, [step, fires, onShow]);

  return {
    step,
    play: () => setStep(0),
    stop: () => setStep(null),
  };
}
