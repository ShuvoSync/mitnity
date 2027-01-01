/* Only for guide.html: draws the padding and the gaps on the real parts, with their sizes. */
(function () {
  function box(page, kind, x, y, w, h, size) {
    if (size < 1 || w < 1 || h < 1) return;
    var area = document.createElement("i");
    area.className = "g-" + kind;
    area.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px";
    var label = document.createElement("b");
    label.className = "g-n";
    label.textContent = Math.round(size);
    label.style.cssText = "left:" + (x + w / 2) + "px;top:" + (y + h / 2) + "px";
    page.append(area, label);
  }
  function measure(page) {
    page.querySelectorAll(".g-p, .g-g, .g-n").forEach(function (old) { old.remove(); });
    var base = page.getBoundingClientRect(), left = base.left + page.clientLeft, top = base.top + page.clientTop;
    page.querySelectorAll("[data-m]").forEach(function (part) {
      var r = part.getBoundingClientRect(), c = getComputedStyle(part), n = parseFloat;
      var bl = n(c.borderLeftWidth), br = n(c.borderRightWidth), bt = n(c.borderTopWidth), bb = n(c.borderBottomWidth);
      var x = r.left - left + bl, y = r.top - top + bt, w = r.width - bl - br, h = r.height - bt - bb;
      var pt = n(c.paddingTop), pr = n(c.paddingRight), pb = n(c.paddingBottom), pl = n(c.paddingLeft);
      box(page, "p", x, y, w, pt, pt);
      box(page, "p", x, y + h - pb, w, pb, pb);
      box(page, "p", x, y + pt, pl, h - pt - pb, pl);
      box(page, "p", x + w - pr, y + pt, pr, h - pt - pb, pr);
      var items = Array.prototype.filter.call(part.childNodes, function (item) { return item.nodeType === 1 || item.textContent.trim(); }).map(function (item) {
        if (item.nodeType === 1) return item.getBoundingClientRect();
        var range = document.createRange(); range.selectNodeContents(item); return range.getBoundingClientRect();
      });
      for (var i = 1; i < items.length; i++) {
        var a = items[i - 1], b = items[i], down = c.flexDirection === "column";
        if (down) box(page, "g", Math.min(a.left, b.left) - left, a.bottom - top, Math.max(a.width, b.width), b.top - a.bottom, b.top - a.bottom);
        else if (b.left > a.right) box(page, "g", a.right - left, r.top - top, b.left - a.right, r.height, b.left - a.right);
      }
    });
  }
  function all() { document.querySelectorAll("[data-measure]").forEach(measure); }
  (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(all);
  window.addEventListener("resize", all);
})();
