import { asset } from '../asset'
/**
 * Every write-up. The laptop's are real stickers on its lid; the others are
 * shown when their object in the room is clicked (see spots.ts).
 *
 * To add one: drop a transparent PNG in public/stickers/ and add an entry to
 * the right list. Widths are in scene units (1 unit = 10 cm).
 *
 * A description is either a paragraph (a string) or bullet points (an array
 * of strings); the panel renders whichever it is given.
 */
interface StickerInfo {
  id: string
  image: string
  width: number
  /** Image height / width. */
  aspect: number
  title: string
  description?: string | string[]
  links?: { label: string; url: string }[]
  /** The actual paper or poster, shown in place of a description. */
  document?: StickerDocument
}

export interface StickerDocument {
  title: string
  /** Label on the button that opens the viewer. */
  action: string
  /** The PDF. */
  file: string
  /** Small first-page image shown in the panel. */
  preview: string
  /** Optional full-size image; single-page posters read better as an image than in a PDF frame. */
  image?: string
}

/**
 * A sticker on a flat back (iPad case, laptop lid). x and y are fractions of
 * that surface seen from above with the hinge at the bottom: x 0 = left edge,
 * 1 = right; y 0 = hinge edge, 1 = far edge.
 */
export interface FlatSticker extends StickerInfo {
  x: number
  y: number
  /** Degrees, counter-clockwise. */
  rotation?: number
}

/** A sticker wrapped around the bottle. */
export interface WrapSticker extends StickerInfo {
  /** Degrees around the bottle; 0 faces the camera when the spin is 0. */
  angle: number
  /** Height of the sticker's centre above the bottle's base. */
  height: number
}

export type StickerData = FlatSticker | WrapSticker

/** From the v1 iPad: school and clubs. Most now belong to things in the room (see spots.ts). */
export const ipadStickers: FlatSticker[] = [
  {
    id: 'harvard', image: asset('/stickers/harvard.png'), width: 0.4, aspect: 1.5692, x: 0.56, y: 0.64,
    title: 'Harvard',
    description:
      'I am currently a freshman at Harvard planning to pursue a concurrent masters in Statistics along with a secondary degree in Computer Science. My current GPA is 3.89 and coursework includes Introduction to Probability (Stat 110), Multivariable Calculus, Chinese, and FYS (Letting Claude Cook).',
  },
  {
    id: 'stat110', image: asset('/stickers/stat110.png'), width: 0.7, aspect: 0.6973, x: 0.8, y: 0.5, rotation: -3,
    title: 'Stat 110',
    description:
      'Learned Probability Theory, Bayesian Statistics, Expected Value, Distributions, Markov Chains, etc. Earned an A, top 20% of a 400 person class.',
  },
  {
    id: 'chinesebx', image: asset('/stickers/chinesebx.png'), width: 0.74, aspect: 1.0844, x: 0.17, y: 0.74,
    title: 'Chinese for Advanced Learners',
    description: 'Native/proficient in Chinese reading, writing, speaking, and listening.',
  },
  {
    // No sticker image: its book cover is drawn in Blender.
    id: 'multivar', image: '', width: 0.7, aspect: 1, x: 0.5, y: 0.5,
    title: 'Multivariable Calculus',
    description:
      'Learned Vectors, Partial Derivatives, Multiple Integrals, Vector Fields, Line and Surface Integrals, etc. Earned an A, top 20% of the class.',
  },
  {
    id: 'hdag', image: asset('/stickers/hdag.png'), width: 0.36, aspect: 0.9714, x: 0.86, y: 0.8, rotation: 4,
    title: 'HDAG',
    description:
      "This semester, I joined Harvard's top data analytics club, working directly with clients who desire high-quality data-backed consulting and software deliverables. Final presentation is not available due to NDA signing.",
  },
  {
    id: 'iuhealth', image: asset('/stickers/iuhealth.png'), width: 0.34, aspect: 1.1497, x: 0.42, y: 0.5, rotation: -2,
    title: 'IU North Hospital',
    description:
      'Service has been, and still remains, a large part of my commitment to my community. I volunteered 300+ hours at my local hospital, where I helped families find hospitalized relatives, managed supplies across the entire hospital, and talked to individual patients. By doing so, I improved my ability to navigate different cultures and heightened my emotional awareness working in the fast-paced environment of the hospital. I also train new volunteers and help them attain this skillset.',
  },
]

/** Laptop: projects. */
export const laptopStickers: FlatSticker[] = [
  {
    id: 'trackinsights', image: asset('/stickers/trackinsights.png'), width: 0.84, aspect: 1, x: 0.18, y: 0.7, rotation: -4,
    title: 'Track Insights',
    description:
      'I built a database of 60,000+ Indiana high school track results and wrote code to reveal systemic inequalities that affect outcomes. I presented our findings at the IATCCC conference, the largest coaches conference in Indiana. Since then, several official high school and collegiate accounts have engaged with the TrackINsights Instagram and website.',
    links: [
      { label: 'trackinsights.org', url: 'https://trackinsights.org' },
      {
        label: 'IndyStar coverage',
        url: 'https://www.indystar.com/story/sports/high-school/2025/04/22/how-can-ihsaa-track-and-field-become-fairer-park-tudor-data-analytics-class-has-thoughts-indiana/82656848007/',
      },
    ],
  },
  {
    id: 'crel', image: asset('/stickers/crel.png'), width: 1.0, aspect: 0.3763, x: 0.5, y: 0.81, rotation: 1,
    title: 'CREL',
    description:
      'I joined a selective (~7% acceptance rate) pro-bono research consulting club on campus. This semester, I collaborated with the Harvard School of Public Health to determine an estimate for the number of deaths caused by cost-related nonadherence during the exclusivity period of a patented pharmaceutical drug. Paper is currently pending.',
  },
  {
    id: 'mechinterp', image: asset('/stickers/mechinterp.png'), width: 0.78, aspect: 0.9929, x: 0.5, y: 0.46,
    title: 'Mechanistic Interpretability paper',
    document: {
      title: "A Small Model Says Yes Without Checking the Math: Locating a Range Heuristic in Qwen2.5-1.5B's Arithmetic Verification",
      action: 'Read the paper',
      file: asset('/docs/mechanistic-interpretability-paper.pdf'),
      preview: asset('/docs/mechanistic-interpretability-paper-preview.jpg'),
    },
  },
  {
    id: 'burise', image: asset('/stickers/burise.png'), width: 0.88, aspect: 1.0016, x: 0.82, y: 0.7,
    title: 'BU RISE',
    document: {
      title: 'Quantifying Political Polarization With Network Science',
      action: 'View the poster',
      file: asset('/docs/bu-rise-poster.pdf'),
      preview: asset('/docs/bu-rise-poster-preview.jpg'),
      image: asset('/docs/bu-rise-poster.jpg'),
    },
  },
  {
    id: 'github', image: asset('/stickers/github.png'), width: 0.74, aspect: 0.4031, x: 0.19, y: 0.21, rotation: 3,
    title: 'GitHub',
    links: [{ label: 'github.com/justins-li', url: 'https://github.com/justins-li' }],
  },
  {
    id: 'linkedin', image: asset('/stickers/linkedin.png'), width: 0.82, aspect: 0.3541, x: 0.81, y: 0.21, rotation: -2,
    title: 'LinkedIn',
    links: [{ label: 'linkedin.com/in/justin-li-data', url: 'https://www.linkedin.com/in/justin-li-data/' }],
  },
  {
    id: 'iu', image: asset('/stickers/iu.png'), width: 0.44, aspect: 1.2861, x: 0.5, y: 0.155, rotation: 2,
    title: 'IU Internship',
    description:
      'I analyzed 15 years (2007–2021) of Optum Clinformatics pharmacy claims to detect adverse events caused by drug–drug interactions, using Python (NumPy, matplotlib). I co-authored a paper published in Scientific Reports.',
    links: [{ label: 'Paper in Scientific Reports', url: 'https://www.nature.com/articles/s41598-025-98528-5' }],
  },
]

/** From the v1 water bottle: hobbies. Most now belong to things in the room (see spots.ts). */
export const bottleStickers: WrapSticker[] = [
  {
    id: 'track', image: asset('/stickers/track.png'), width: 0.66, aspect: 0.4737, angle: -20, height: 1.2,
    title: 'Track',
    description:
      'I ran varsity track and cross country for 4 years, and was captain for 2 years. Not only did it teach me how to be resilient, but also that doing hard things gives way to reflection and new ideas. Now every time I get stuck on a coding problem, I go on a walk or a run before tackling it again.',
  },
  {
    id: 'swim', image: asset('/stickers/swim.png'), width: 0.56, aspect: 0.7516, angle: 70, height: 0.75,
    title: 'Swim',
    description:
      'I spontaneously joined the swim team to prove to myself that, after four years of resume-building and preparing to get into a prestigious university, I could in fact start anew and succeed. What initially felt like learning how to walk again turned more natural after months of 5am morning practices. Now I regularly swim to prepare for local triathlons or cross training in general.',
  },
  {
    id: 'ultimate', image: asset('/stickers/ultimate.png'), width: 0.54, aspect: 1, angle: 160, height: 1.05,
    title: 'Ultimate Frisbee',
    description:
      "I am a member of Harvard's Travel Frisbee team. I joined because the difficulty of learning a new skill excites me. Despite initially thinking that I wouldn't have enough time for three 2-hour practices and a tournament a week, I am now a firm believer that you can make time for anything you're passionate about.",
  },
  {
    id: 'music', image: asset('/stickers/music.png'), width: 0.36, aspect: 2.2389, angle: 250, height: 0.82,
    title: 'Music',
    description:
      "I've played the violin for 12 years. Beyond the experience I gained as concertmaster, soloist, and composer, I felt that having a creative outlet increased the quality of my work outside music. During my fall semester as a freshman, I joined the Harvard Pops Orchestra to continue allowing creativity to guide my work in Computer Science and Statistics.",
  },
]
