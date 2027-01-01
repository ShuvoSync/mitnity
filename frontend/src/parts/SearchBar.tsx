import { Icon } from "./Icon";

/** A normal form, so it also works before the page is fully loaded. */
export function SearchBar({ big = false, className = "", value = "" }: { big?: boolean; className?: string; value?: string }) {
  return (
    <form className={`${className} m-search ${big ? "" : "m-search--small"}`} role="search" action="/search">
      <Icon name="search" />
      <input
        key={value}
        type="search"
        name="search"
        defaultValue={value}
        maxLength={100}
        aria-label={big ? "Search events" : "Search events, top bar"}
        placeholder={big ? "Search events" : "Search"}
      />
    </form>
  );
}
