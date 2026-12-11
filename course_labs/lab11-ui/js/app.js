/* Үрчилье — Лаб 11 интерфэйсийн удирдлага */
(function () {
  'use strict';

  const A = window.UrchilyeAuth;
  const store = A.createStore();
  const device = A.deviceLabel(navigator.userAgent);
  const $ = (sel, ctx) => (ctx || document).querySelector(sel);
  const $$ = (sel, ctx) => Array.from((ctx || document).querySelectorAll(sel));

  const AUTH_VIEWS = ['login', 'register', 'forgot'];
  const APP_PAGES = ['home', 'profile'];
  const TITLES = {
    login: 'Нэвтрэх', register: 'Бүртгүүлэх', forgot: 'Нууц үг сэргээх', home: 'Нүүр', profile: 'Профайл'
  };
  const INTEREST_ICONS = { 'Үрчлэх': '🏡', 'Үрчлүүлэх': '💝', 'Төөрсөн': '🔍', 'Олдсон': '📍' };
  const AVATAR_COLORS = ['#2f7a55', '#e07a5f', '#3d7ea6', '#c48a1c', '#8a5cb8', '#2a9d8f'];

  // ---------- Туслах ----------
  function formatTime(value) {
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return value || '';
    const pad = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }
  function formatDate(value) {
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return value || '';
    return `${d.getFullYear()} оны ${d.getMonth() + 1}-р сарын ${d.getDate()}`;
  }
  function paintAvatar(el, username) {
    const name = username || '?';
    let hash = 0;
    for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
    el.textContent = name.charAt(0).toUpperCase();
    el.style.background = AVATAR_COLORS[hash % AVATAR_COLORS.length];
  }

  function toast(message, type) {
    const region = $('#toast-region');
    while (region.children.length >= 2) region.firstElementChild.remove();
    const el = document.createElement('div');
    el.className = `toast${type === 'error' ? ' error' : ''}`;
    el.textContent = message;
    region.appendChild(el);
    setTimeout(() => {
      el.classList.add('leaving');
      el.addEventListener('animationend', () => el.remove(), { once: true });
      setTimeout(() => el.remove(), 400);
    }, 3200);
  }

  function showAlert(el, message, type) {
    el.textContent = message;
    el.className = `alert ${type || 'error'}`;
    el.hidden = false;
  }
  function hideAlert(el) { el.hidden = true; }

  function setError(input, message) {
    input.setAttribute('aria-invalid', String(Boolean(message)));
    const err = document.getElementById(`${input.id}-error`);
    if (err) err.textContent = message || '';
  }
  function clearErrors(form) {
    $$('[aria-invalid]', form).forEach((i) => setError(i, ''));
    $$('.field-error', form).forEach((e) => { e.textContent = ''; });
  }

  function setBusy(button, busy, label) {
    if (busy) {
      button.dataset.label = button.textContent;
      button.disabled = true;
      const spinner = document.createElement('span');
      spinner.className = 'spinner';
      spinner.setAttribute('aria-hidden', 'true');
      button.replaceChildren(spinner, document.createTextNode(label || 'Түр хүлээнэ үү…'));
    } else {
      button.disabled = false;
      button.textContent = button.dataset.label || button.textContent;
    }
  }

  function fillLocations(select) {
    A.LOCATIONS.forEach((loc) => {
      const opt = document.createElement('option');
      opt.value = loc;
      opt.textContent = loc;
      select.appendChild(opt);
    });
  }
  function fillChips(container, name) {
    A.INTERESTS.forEach((value) => {
      const label = document.createElement('label');
      label.className = 'chip';
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.name = name;
      input.value = value;
      const span = document.createElement('span');
      span.textContent = `${INTEREST_ICONS[value]} ${value}`;
      label.append(input, span);
      container.appendChild(label);
    });
  }
  const checkedValues = (name) => $$(`input[name="${name}"]:checked`).map((i) => i.value);

  // ---------- Маршрутчлал (#/login, #/register, #/forgot, #/home, #/profile) ----------
  function currentRoute() {
    return (location.hash.replace(/^#\/?/, '') || '').split(/[/?]/)[0];
  }

  function route() {
    const requested = currentRoute();
    const user = store.currentUser();
    if (!user) {
      const view = AUTH_VIEWS.includes(requested) ? requested : 'login';
      if (requested !== view) history.replaceState(null, '', `#/${view}`);
      showAuth(view);
    } else {
      const page = APP_PAGES.includes(requested) ? requested : 'home';
      if (requested !== page) history.replaceState(null, '', `#/${page}`);
      showApp(page, user);
    }
  }

  let firstRender = true;
  let registerStep = 1;
  function focusHeading(container) {
    if (firstRender) { firstRender = false; return; }
    const h = $('h1', container);
    if (h) h.focus({ preventScroll: true });
  }

  function showAuth(view) {
    document.body.classList.add('auth-active');
    $('#auth-screen').hidden = false;
    $('#app-screen').hidden = true;
    $$('[data-view]').forEach((s) => { s.hidden = s.dataset.view !== view; });
    $$('[data-seg]').forEach((a) => {
      if (a.dataset.seg === view) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    $('.segmented').hidden = view === 'forgot';
    if (view === 'register') showStep(registerStep);
    document.title = `${TITLES[view]} · Үрчилье`;
    window.scrollTo(0, 0);
    focusHeading($(`[data-view="${view}"]`));
  }

  function showApp(page, user) {
    document.body.classList.remove('auth-active');
    $('#auth-screen').hidden = true;
    $('#app-screen').hidden = false;
    $$('[data-page]').forEach((s) => { s.hidden = s.dataset.page !== page; });
    $$('[data-nav]').forEach((a) => {
      if (a.dataset.nav === page) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    paintAvatar($('#top-avatar'), user.username);
    if (page === 'home') renderHome(user);
    if (page === 'profile') renderProfile(user);
    document.title = `${TITLES[page]} · Үрчилье`;
    window.scrollTo(0, 0);
    focusHeading($(`[data-page="${page}"]`));
  }

  window.addEventListener('hashchange', route);

  // ---------- Нийтлэг ----------
  $$('[data-reveal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const input = document.getElementById(btn.dataset.reveal);
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-pressed', String(show));
      btn.setAttribute('aria-label', show ? 'Нууц үг нуух' : 'Нууц үг харуулах');
      input.focus();
    });
  });

  document.addEventListener('click', (e) => {
    const soon = e.target.closest('[data-soon]');
    if (soon) toast(`«${soon.dataset.soon}» хэсэг дараагийн хувилбарт нэмэгдэнэ 🐾`);
  });

  // ---------- Нэвтрэх ----------
  const loginForm = $('#login-form');
  const loginId = $('#login-id');
  const loginPw = $('#login-password');
  const loginBtn = $('#login-submit');
  const loginAlert = $('#login-alert');
  let lockTimer = null;

  loginPw.addEventListener('keyup', (e) => {
    if (typeof e.getModifierState === 'function') $('#login-caps').hidden = !e.getModifierState('CapsLock');
  });
  loginId.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !loginPw.value) { e.preventDefault(); loginPw.focus(); }
  });

  function startLockCountdown(seconds) {
    clearInterval(lockTimer);
    let left = seconds;
    loginBtn.disabled = true;
    const tick = () => {
      if (left <= 0) {
        clearInterval(lockTimer);
        loginBtn.disabled = false;
        loginBtn.textContent = 'Нэвтрэх';
        hideAlert(loginAlert);
        return;
      }
      loginBtn.textContent = `${left} секундын дараа оролдоно уу`;
      left -= 1;
    };
    tick();
    lockTimer = setInterval(tick, 1000);
  }

  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideAlert(loginAlert);
    const id = loginId.value.trim();
    const pw = loginPw.value;
    if (!id || !pw) {
      showAlert(loginAlert, 'Хэрэглэгчийн нэр эсвэл нууц үг хоосон байна');
      (id ? loginPw : loginId).focus();
      return;
    }
    setBusy(loginBtn, true, 'Шалгаж байна…');
    const res = await store.login(id, pw, { remember: $('#login-remember').checked, device });
    setBusy(loginBtn, false);

    if (res.ok) {
      loginForm.reset();
      $('#login-caps').hidden = true;
      location.hash = '#/home';
      toast(`Тавтай морил, ${res.user.username}! 🎉`);
      return;
    }
    if (res.reason === 'locked') {
      showAlert(loginAlert, 'Олон удаа буруу оруулсан тул түр хаагдлаа. Аюулгүй байдлын үүднээс 1 минут хүлээнэ үү.');
      startLockCountdown(res.retryIn);
      return;
    }
    const extra = res.remaining <= 2 ? ` Дахиад ${res.remaining} оролдлого үлдлээ.` : '';
    showAlert(loginAlert, `Хэрэглэгчийн нэр эсвэл нууц үг буруу байна.${extra}`);
    loginPw.select();
  });

  // ---------- Бүртгүүлэх (2 алхам) ----------
  const regForm = $('#register-form');
  const regAlert = $('#register-alert');
  const reg = {
    username: $('#reg-username'), email: $('#reg-email'), password: $('#reg-password'),
    confirm: $('#reg-confirm'), phone: $('#reg-phone'), location: $('#reg-location'), terms: $('#reg-terms')
  };
  fillLocations(reg.location);
  fillLocations($('#pf-location'));
  fillChips($('#reg-interests'), 'reg-interest');
  fillChips($('#pf-interests'), 'pf-interest');

  function showStep(step) {
    registerStep = step;
    $('#reg-step-1').hidden = step !== 1;
    $('#reg-step-2').hidden = step !== 2;
    $('#stepper-bar').style.width = step === 1 ? '50%' : '100%';
    $('#step-label').textContent = step === 1 ? 'Алхам 1 / 2 · Бүртгэлийн мэдээлэл' : 'Алхам 2 / 2 · Танилцуулга';
    $('#register-title').textContent = step === 1 ? 'Бүртгэл үүсгэх' : 'Бараг боллоо! 🐾';
    $('#register-sub').textContent = step === 1
      ? 'Хэдхэн секундэд бүртгүүлээд зарлалаа оруулаарай.'
      : 'Эдгээр мэдээлэл таны зарлалыг хүмүүст илүү ойлгомжтой болгоно.';
  }

  const step1Rules = [
    [reg.username, () => A.validators.username(reg.username.value) || (store.isTaken('username', reg.username.value) ? 'Энэ нэр бүртгэгдсэн байна' : '')],
    [reg.email, () => A.validators.email(reg.email.value) || (store.isTaken('email', reg.email.value) ? 'Энэ имэйлээр бүртгэл үүссэн байна' : '')],
    [reg.password, () => A.validators.password(reg.password.value)],
    [reg.confirm, () => A.validators.confirm(reg.password.value, reg.confirm.value)]
  ];
  const allRules = step1Rules.concat([[reg.phone, () => A.validators.phone(reg.phone.value)]]);

  // Талбараас гарах үед шалгах, засах үед алдааг шинэчлэх
  allRules.forEach(([input, rule]) => {
    input.addEventListener('blur', (e) => {
      // Товч дарахад алдааны мөр гарч товчийг түлхэхээс сэргийлнэ (submit өөрөө шалгана)
      const next = e.relatedTarget;
      if (next && (next.type === 'submit' || next.id === 'reg-back')) return;
      setTimeout(() => { if (input.value) setError(input, rule()); }, 150);
    });
    input.addEventListener('input', () => {
      if (input.getAttribute('aria-invalid') === 'true') setError(input, rule());
    });
  });
  reg.phone.addEventListener('input', () => { reg.phone.value = reg.phone.value.replace(/\D/g, '').slice(0, 8); });
  $('#pf-phone').addEventListener('input', (e) => { e.target.value = e.target.value.replace(/\D/g, '').slice(0, 8); });

  const STRENGTH_TEXT = ['Үсэг, тоо, тэмдэгт холивол илүү хүчтэй.', 'Сул нууц үг', 'Дунд зэрэг', 'Сайн нууц үг', 'Маш хүчтэй 💪'];
  reg.password.addEventListener('input', () => {
    const level = A.passwordStrength(reg.password.value);
    $('#reg-strength').dataset.level = String(level);
    $('#reg-strength-text').textContent = STRENGTH_TEXT[level];
    if (reg.confirm.value && reg.confirm.getAttribute('aria-invalid') === 'true') {
      setError(reg.confirm, A.validators.confirm(reg.password.value, reg.confirm.value));
    }
  });

  function validate(rules) {
    let first = null;
    rules.forEach(([input, rule]) => {
      const msg = rule();
      setError(input, msg);
      if (msg && !first) first = input;
    });
    return first;
  }

  $('#reg-back').addEventListener('click', () => { hideAlert(regAlert); showStep(1); reg.username.focus(); });

  regForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideAlert(regAlert);

    if (registerStep === 1) {
      const invalid = validate(step1Rules);
      if (invalid) { invalid.focus(); return; }
      showStep(2);
      reg.phone.focus();
      return;
    }

    const invalid = validate([[reg.phone, () => A.validators.phone(reg.phone.value)]]);
    const termsMsg = reg.terms.checked ? '' : 'Үргэлжлүүлэхийн тулд нөхцөлийг зөвшөөрнө үү';
    $('#reg-terms-error').textContent = termsMsg;
    if (invalid || termsMsg) { (invalid || reg.terms).focus(); return; }

    const btn = $('#reg-submit');
    setBusy(btn, true, 'Үүсгэж байна…');
    const password = reg.password.value;
    const res = await store.register({
      username: reg.username.value, email: reg.email.value, phone: reg.phone.value,
      location: reg.location.value, interests: checkedValues('reg-interest'),
      password, confirm: reg.confirm.value
    });
    if (!res.ok) {
      setBusy(btn, false);
      // Нэр/имэйл энэ хооронд давхцсан бол эхний алхам руу буцаана
      showStep(1);
      Object.entries(res.errors).forEach(([k, msg]) => { if (reg[k]) setError(reg[k], msg); });
      showAlert(regAlert, 'Зарим мэдээллийг засна уу');
      return;
    }
    // Бүртгүүлсний дараа автоматаар нэвтрүүлнэ
    await store.login(res.user.username, password, { remember: true, device });
    setBusy(btn, false);
    regForm.reset();
    $('#reg-strength').dataset.level = '0';
    $('#reg-strength-text').textContent = STRENGTH_TEXT[0];
    clearErrors(regForm);
    showStep(1);
    location.hash = '#/home';
    toast('Бүртгэл амжилттай үүслээ! Үрчильед тавтай морил 🎉');
  });

  // ---------- Нууц үг сэргээх ----------
  $('#forgot-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const input = $('#forgot-email');
    const msg = A.validators.email(input.value);
    setError(input, msg);
    if (msg) { input.focus(); return; }
    // Бүртгэл байгаа эсэхийг илчлэхгүй ерөнхий хариу
    showAlert($('#forgot-alert'),
      'Хэрэв энэ имэйлээр бүртгэл байгаа бол сэргээх холбоос илгээгдэнэ. Демо хувилбарт имэйл илгээх нь сервер холбогдсоны дараа ажиллана.', 'info');
    input.value = '';
  });

  // ---------- Нүүр ----------
  function renderHome(user) {
    $('#home-name').textContent = user.username;
    const d = new Date();
    const days = ['Ням', 'Даваа', 'Мягмар', 'Лхагва', 'Пүрэв', 'Баасан', 'Бямба'];
    $('#home-date').textContent = `${d.getMonth() + 1}-р сарын ${d.getDate()}, ${days[d.getDay()]} гараг`;
  }

  // ---------- Профайл ----------
  function renderProfile(user) {
    paintAvatar($('#profile-avatar'), user.username);
    $('#profile-username').textContent = user.username;
    $('#profile-email').textContent = user.email;
    $('#profile-joined').textContent = `Бүртгүүлсэн: ${formatDate(user.joined)}`;
    $('#pw-username').value = user.username;

    const pf = $('#profile-form');
    clearErrors(pf);
    $('#pf-phone').value = user.phone || '';
    $('#pf-location').value = user.location || '';
    $$('input[name="pf-interest"]').forEach((c) => { c.checked = (user.interests || []).includes(c.value); });

    const list = $('#history-list');
    list.replaceChildren();
    const items = store.historyFor(user.username, 5);
    if (!items.length) {
      const li = document.createElement('li');
      li.className = 'history-empty';
      li.textContent = 'Нэвтрэх түүх олдсонгүй';
      list.appendChild(li);
      return;
    }
    items.forEach((h) => {
      const li = document.createElement('li');
      const icon = document.createElement('span');
      icon.className = 'history-icon';
      icon.setAttribute('aria-hidden', 'true');
      icon.textContent = /Утас|Таблет/.test(h.device || '') ? '📱' : '💻';
      const main = document.createElement('div');
      main.className = 'history-main';
      const dev = document.createElement('p');
      dev.className = 'history-device';
      dev.textContent = h.device || 'Тодорхойгүй төхөөрөмж';
      const time = document.createElement('p');
      time.className = 'history-time';
      time.textContent = formatTime(h.time);
      main.append(dev, time);
      const badge = document.createElement('span');
      badge.className = `badge ${h.success ? 'badge-ok' : 'badge-fail'}`;
      badge.textContent = h.success ? 'Амжилттай' : 'Амжилтгүй';
      li.append(icon, main, badge);
      list.appendChild(li);
    });
  }

  $('#profile-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const user = store.currentUser();
    if (!user) {
      route();
      return;
    }
    const res = store.updateProfile(user.id, {
      phone: $('#pf-phone').value, location: $('#pf-location').value, interests: checkedValues('pf-interest')
    });
    if (!res.ok) {
      if (res.errors.phone) { setError($('#pf-phone'), res.errors.phone); $('#pf-phone').focus(); }
      return;
    }
    setError($('#pf-phone'), '');
    toast('Мэдээлэл хадгалагдлаа ✅');
  });

  $('#password-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const user = store.currentUser();
    if (!user) {
      route();
      return;
    }
    clearErrors(form);
    const fields = { current: $('#pw-current'), next: $('#pw-next'), confirm: $('#pw-confirm') };
    const btn = $('button[type="submit"]', form);
    setBusy(btn, true, 'Шинэчилж байна…');
    const res = await store.changePassword(user.id, fields.current.value, fields.next.value, fields.confirm.value);
    setBusy(btn, false);
    if (!res.ok) {
      let first = null;
      Object.entries(res.errors).forEach(([k, msg]) => {
        if (fields[k]) { setError(fields[k], msg); if (!first) first = fields[k]; }
      });
      if (first) first.focus();
      return;
    }
    form.reset();
    $('#pw-username').value = user.username;
    toast('Нууц үг амжилттай солигдлоо 🔒');
  });

  $('#logout-btn').addEventListener('click', () => {
    store.logout();
    location.hash = '#/login';
    toast('Системээс гарлаа. Дахин уулзъя! 👋');
  });

  const dialog = $('#confirm-dialog');
  // <dialog> нь бүх орчин үеийн хөтөчид дэмжигддэг тул window.confirm() нөөц хувилбар хэрэггүй
  $('#delete-btn').addEventListener('click', () => dialog.showModal());
  function deleteAccount() {
    const user = store.currentUser();
    if (user) store.deleteUser(user.id);
    location.hash = '#/register';
    toast('Бүртгэл устгагдлаа');
  }
  dialog.addEventListener('close', () => { if (dialog.returnValue === 'confirm') deleteAccount(); dialog.returnValue = ''; });

  // Өөр таб дээр гарсан/нэвтэрсэн бол энэ табыг шинэчилнэ
  window.addEventListener('storage', (e) => {
    if (e.key === A.KEYS.session || e.key === A.KEYS.users) route();
  });

  route();
})();
