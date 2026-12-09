(function () {
  var root = document.documentElement;
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  if (!("IntersectionObserver" in window) || calm.matches) {
    return;
  }
  root.classList.add("motion");

  var SELECTOR = ".ticket, .postcard, .place, .booking, .detail-photo, .next-trip, .fan-card, .gallery-card, .hero-card, .journey-photo";

  function reveal() {
    var pending = Array.prototype.slice.call(document.querySelectorAll(SELECTOR));

    function show(item, order) {
      item.style.setProperty("--order", order);
      item.classList.add("is-in");
      observer.unobserve(item);
      pending.splice(pending.indexOf(item), 1);
    }

    var observer = new IntersectionObserver(function (entries) {
      var order = 0;
      entries.forEach(function (entry) {
        if (entry.isIntersecting && pending.indexOf(entry.target) !== -1) {
          show(entry.target, order);
          order = Math.min(order + 1, 4);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.1 });

    pending.forEach(function (item) {
      observer.observe(item);
    });

    var waiting = false;
    window.addEventListener("scroll", function () {
      if (waiting) {
        return;
      }
      waiting = true;
      window.requestAnimationFrame(function () {
        waiting = false;
        pending.slice().forEach(function (item) {
          if (item.getBoundingClientRect().bottom < 0) {
            show(item, 0);
          }
        });
      });
    }, { passive: true });
  }

  function compactBar() {
    var bar = document.querySelector(".bar");
    if (!bar) {
      return;
    }
    var compact = false;
    var update = function () {
      var y = window.scrollY;
      if (!compact && y > 48) {
        compact = true;
      } else if (compact && y < 8) {
        compact = false;
      } else {
        return;
      }
      bar.classList.toggle("is-scrolled", compact);
    };
    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  function start() {
    reveal();
    compactBar();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
