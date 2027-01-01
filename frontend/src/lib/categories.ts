import type { Category } from "./types";

// The look of each event type. To give a type its own colour and picture: add a
// tint- and dot- colour in design/tokens.css, a class in design/components.css, a
// picture in design/pictures, and change its line here.
type Look = { name: string; short: string; css: string; picture: string };

const plain = (name: string, short = name): Look => ({ name, short, css: "m-other", picture: "ticket" });

export const CATEGORIES: Record<Category, Look> = {
  music: { name: "Music", short: "Music", css: "m-music", picture: "note" },
  food: { name: "Food and drink", short: "Food", css: "m-food", picture: "burger" },
  sports: { name: "Sports", short: "Sports", css: "m-sports", picture: "trophy" },
  family: { name: "Family", short: "Family", css: "m-family", picture: "balloons" },
  arts: { name: "Arts and culture", short: "Arts", css: "m-arts", picture: "palette" },
  business: { name: "Business", short: "Business", css: "m-business", picture: "briefcase" },
  community: plain("Community"),
  education: plain("Education"),
  health: plain("Health and wellness", "Health"),
  religion: plain("Religion"),
  tech: plain("Technology"),
  other: plain("Other"),
};

/** The big cards on the home page. */
export const HOME_TYPES: Category[] = ["music", "food", "sports", "family"];

export const look = (category: string): Look => CATEGORIES[category as Category] ?? CATEGORIES.other;
