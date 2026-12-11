/*
 * Үрчилье — нэвтрэлтийн логик (UI-аас тусдаа).
 * Хөтчид window.UrchilyeAuth, Node/Jest-д module.exports хэлбэрээр ашиглана.
 * Анхаар: энэ нь хөтөч дээрх демо. Бодит системд бүртгэл, хэш, сесс сервер талд байна.
 */
(function (root, factory) {
  const api = factory(root);
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.UrchilyeAuth = api;
})(typeof window !== 'undefined' ? window : globalThis, function (root) {
  'use strict';

  const KEYS = {
    users: 'urchilye.users',
    history: 'urchilye.loginHistory',
    session: 'urchilye.session',
    lockouts: 'urchilye.lockouts'
  };
  const MAX_ATTEMPTS = 5;
  const LOCK_MS = 60 * 1000;
  const HISTORY_LIMIT = 200;

  const LOCATIONS = [
    'Баянгол', 'Баянзүрх', 'Сонгинохайрхан', 'Сүхбаатар', 'Хан-Уул',
    'Чингэлтэй', 'Налайх', 'Багануур', 'Багахангай', 'Орон нутаг'
  ];
  const INTERESTS = ['Үрчлэх', 'Үрчлүүлэх', 'Төөрсөн', 'Олдсон'];

  // ---------- Баталгаажуулалт ----------
  const validators = {
    username(value) {
      const v = (value || '').trim();
      if (!v) return 'Хэрэглэгчийн нэрээ оруулна уу';
      if (!/^[A-Za-z0-9_]{3,20}$/.test(v)) return '3–20 тэмдэгт: латин үсэг, тоо, доогуур зураас';
      return '';
    },
    email(value) {
      const v = (value || '').trim();
      if (!v) return 'Имэйл хаягаа оруулна уу';
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) return 'Имэйл хаягийн хэлбэр буруу байна';
      return '';
    },
    phone(value) {
      const v = (value || '').replace(/\s/g, '');
      if (!v) return '';
      if (!/^[0-9]{8}$/.test(v)) return 'Утасны дугаар 8 оронтой тоо байна';
      return '';
    },
    password(value) {
      const v = value || '';
      if (!v) return 'Нууц үгээ оруулна уу';
      if (v.length < 8) return 'Хамгийн багадаа 8 тэмдэгт байна';
      if (!/[A-Za-z]/.test(v) || !/[0-9]/.test(v)) return 'Үсэг болон тоо хоёуланг агуулна уу';
      return '';
    },
    confirm(password, confirmValue) {
      if (!confirmValue) return 'Нууц үгээ дахин оруулна уу';
      if (password !== confirmValue) return 'Нууц үгүүд тохирохгүй байна';
      return '';
    }
  };

  function passwordStrength(pw) {
    if (!pw) return 0;
    let score = 0;
    if (pw.length >= 8) score++;
    if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
    if (/[0-9]/.test(pw)) score++;
    if (/[^A-Za-z0-9]/.test(pw) || pw.length >= 12) score++;
    return Math.max(1, score);
  }

  // ---------- Хэш ----------
  function toHex(bytes) {
    return Array.from(bytes).map((b) => b.toString(16).padStart(2, '0')).join('');
  }

  function makeSalt() {
    const arr = new Uint8Array(16);
    if (root.crypto && root.crypto.getRandomValues) root.crypto.getRandomValues(arr);
    else for (let i = 0; i < arr.length; i++) arr[i] = Math.floor(Math.random() * 256);
    return toHex(arr);
  }

  async function hashPassword(password, salt) {
    const text = `${salt}:${password}`;
    if (root.crypto && root.crypto.subtle && typeof TextEncoder !== 'undefined') {
      const buf = await root.crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
      return toHex(new Uint8Array(buf));
    }
    let h = 5381;
    for (let i = 0; i < text.length; i++) h = ((h << 5) + h + text.charCodeAt(i)) >>> 0;
    return `djb2-${h.toString(16)}`;
  }

  // ---------- Төхөөрөмж ----------
  function deviceLabel(userAgent) {
    const ua = userAgent || '';
    let kind = 'Компьютер';
    if (/iPad|Tablet/i.test(ua)) kind = 'Таблет';
    else if (/iPhone|Android.*Mobile|Mobile/i.test(ua)) kind = 'Утас';
    let browser = 'Хөтөч';
    if (/Edg\//.test(ua)) browser = 'Edge';
    else if (/Firefox\//.test(ua)) browser = 'Firefox';
    else if (/Chrome\//.test(ua)) browser = 'Chrome';
    else if (/Safari\//.test(ua)) browser = 'Safari';
    return `${kind} · ${browser}`;
  }

  // ---------- Хадгалалт ----------
  function safeStorage(getter) {
    try {
      const s = getter();
      const probe = '__urchilye_probe__';
      s.setItem(probe, '1');
      s.removeItem(probe);
      return s;
    } catch {
      // localStorage хаалттай (private горим, Node) бол санах ойд хадгална
      const mem = new Map();
      return {
        getItem: (k) => (mem.has(k) ? mem.get(k) : null),
        setItem: (k, v) => mem.set(k, String(v)),
        removeItem: (k) => mem.delete(k)
      };
    }
  }

  function readJSON(storage, key, fallback) {
    try {
      const raw = storage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      // Эвдэрсэн JSON бол анхны утгыг буцаана
      return fallback;
    }
  }

  function createStore(options) {
    const config = options || {};
    const local = config.local || safeStorage(() => root.localStorage);
    const session = config.session || safeStorage(() => root.sessionStorage);
    const now = config.now || (() => Date.now());

    const getUsers = () => readJSON(local, KEYS.users, []);
    const saveUsers = (users) => local.setItem(KEYS.users, JSON.stringify(users));
    const getHistory = () => readJSON(local, KEYS.history, []);
    const saveHistory = (h) => local.setItem(KEYS.history, JSON.stringify(h.slice(0, HISTORY_LIMIT)));
    const getLocks = () => readJSON(local, KEYS.lockouts, {});
    const saveLocks = (l) => local.setItem(KEYS.lockouts, JSON.stringify(l));

    function findUser(identifier) {
      const key = (identifier || '').trim().toLowerCase();
      if (!key) return null;
      return getUsers().find((u) => u.username.toLowerCase() === key || u.email === key) || null;
    }

    function isTaken(field, value) {
      const v = (value || '').trim().toLowerCase();
      return getUsers().some((u) => (field === 'email' ? u.email : u.username.toLowerCase()) === v);
    }

    function addHistory(username, success, device) {
      const h = getHistory();
      h.unshift({ id: `${now()}-${Math.random().toString(36).slice(2, 7)}`, username, time: new Date(now()).toISOString(), success, device: device || '' });
      saveHistory(h);
    }

    function setSession(userId, remember) {
      local.removeItem(KEYS.session);
      session.removeItem(KEYS.session);
      (remember ? local : session).setItem(KEYS.session, JSON.stringify(userId));
    }

    async function register(data) {
      const errors = {};
      const username = (data.username || '').trim();
      const email = (data.email || '').trim().toLowerCase();
      const phone = (data.phone || '').replace(/\s/g, '');
      [['username', validators.username(username)], ['email', validators.email(email)], ['phone', validators.phone(phone)],
        ['password', validators.password(data.password)], ['confirm', validators.confirm(data.password, data.confirm)]]
        .forEach(([k, msg]) => { if (msg) errors[k] = msg; });
      if (!errors.username && isTaken('username', username)) errors.username = 'Энэ нэр бүртгэгдсэн байна';
      if (!errors.email && isTaken('email', email)) errors.email = 'Энэ имэйлээр бүртгэл үүссэн байна';
      if (Object.keys(errors).length) return { ok: false, errors };

      const salt = makeSalt();
      const user = {
        id: `${now()}${Math.floor(Math.random() * 1000)}`,
        username,
        email,
        phone,
        location: LOCATIONS.includes(data.location) ? data.location : '',
        interests: (data.interests || []).filter((i) => INTERESTS.includes(i)),
        salt,
        password: await hashPassword(data.password, salt),
        joined: new Date(now()).toISOString()
      };
      const users = getUsers();
      users.push(user);
      saveUsers(users);
      return { ok: true, user };
    }

    async function login(identifier, password, options) {
      const opts = options || {};
      const key = (identifier || '').trim().toLowerCase();
      const user = findUser(key);
      const lockKey = user ? user.username.toLowerCase() : key;
      const locks = getLocks();
      const lock = locks[lockKey] || { count: 0, until: 0 };

      if (lock.until > now()) {
        return { ok: false, reason: 'locked', retryIn: Math.ceil((lock.until - now()) / 1000) };
      }

      const ok = Boolean(user) && (await hashPassword(password || '', user.salt)) === user.password;
      addHistory(user ? user.username : (identifier || '').trim(), ok, opts.device);

      if (ok) {
        delete locks[lockKey];
        saveLocks(locks);
        setSession(user.id, opts.remember !== false);
        return { ok: true, user };
      }

      lock.count += 1;
      if (lock.count >= MAX_ATTEMPTS) {
        lock.count = 0;
        lock.until = now() + LOCK_MS;
        locks[lockKey] = lock;
        saveLocks(locks);
        return { ok: false, reason: 'locked', retryIn: Math.ceil(LOCK_MS / 1000) };
      }
      locks[lockKey] = lock;
      saveLocks(locks);
      return { ok: false, reason: 'invalid', remaining: MAX_ATTEMPTS - lock.count };
    }

    function currentUser() {
      const id = readJSON(session, KEYS.session, null) ?? readJSON(local, KEYS.session, null);
      if (id === null || id === undefined) return null;
      return getUsers().find((u) => String(u.id) === String(id)) || null;
    }

    function logout() {
      local.removeItem(KEYS.session);
      session.removeItem(KEYS.session);
    }

    function historyFor(username, limit) {
      const name = (username || '').toLowerCase();
      return getHistory()
        .filter((h) => (h.username || '').toLowerCase() === name)
        .slice(0, limit || 5)
        .map((h) => ({
          ...h,
          // Хуучин (лаб 11-ийн анхны) хувилбарын бичлэгийг дэмжинэ
          success: typeof h.success === 'boolean' ? h.success : h.status === 'Амжилттай',
          time: h.time || h.timestamp
        }));
    }

    function updateProfile(id, patch) {
      const phone = (patch.phone || '').replace(/\s/g, '');
      const phoneError = validators.phone(phone);
      if (phoneError) return { ok: false, errors: { phone: phoneError } };
      const users = getUsers();
      const user = users.find((u) => String(u.id) === String(id));
      if (!user) return { ok: false, errors: { form: 'Хэрэглэгч олдсонгүй' } };
      user.phone = phone;
      user.location = LOCATIONS.includes(patch.location) ? patch.location : '';
      user.interests = (patch.interests || []).filter((i) => INTERESTS.includes(i));
      saveUsers(users);
      return { ok: true, user };
    }

    async function changePassword(id, current, next, confirmValue) {
      const users = getUsers();
      const user = users.find((u) => String(u.id) === String(id));
      if (!user) return { ok: false, errors: { form: 'Хэрэглэгч олдсонгүй' } };
      if ((await hashPassword(current || '', user.salt)) !== user.password) {
        return { ok: false, errors: { current: 'Одоогийн нууц үг буруу байна' } };
      }
      const errors = {};
      const nextErr = validators.password(next);
      if (nextErr) errors.next = nextErr;
      else if (next === current) errors.next = 'Шинэ нууц үг хуучнаасаа ялгаатай байх ёстой';
      const confirmErr = validators.confirm(next, confirmValue);
      if (confirmErr) errors.confirm = confirmErr;
      if (Object.keys(errors).length) return { ok: false, errors };
      user.salt = makeSalt();
      user.password = await hashPassword(next, user.salt);
      saveUsers(users);
      return { ok: true };
    }

    function deleteUser(id) {
      const users = getUsers();
      const user = users.find((u) => String(u.id) === String(id));
      if (!user) return false;
      saveUsers(users.filter((u) => u !== user));
      const name = user.username.toLowerCase();
      saveHistory(getHistory().filter((h) => (h.username || '').toLowerCase() !== name));
      logout();
      return true;
    }

    return { findUser, isTaken, register, login, currentUser, logout, historyFor, updateProfile, changePassword, deleteUser };
  }

  return {
    KEYS, MAX_ATTEMPTS, LOCK_MS, LOCATIONS, INTERESTS,
    validators, passwordStrength, hashPassword, makeSalt, deviceLabel, createStore
  };
});
