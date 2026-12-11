const Auth = require('./auth-core');

function memoryStorage() {
  const data = new Map();
  return {
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => data.set(k, String(v)),
    removeItem: (k) => data.delete(k),
  };
}

function makeStore(startAt = 1_700_000_000_000) {
  let clock = startAt;
  const store = Auth.createStore({
    local: memoryStorage(),
    session: memoryStorage(),
    now: () => clock,
  });
  return { store, advance: (ms) => { clock += ms; } };
}

const validUser = {
  username: 'bolor',
  email: 'Bolor@Mail.mn',
  phone: '99 11 2233',
  location: 'Хан-Уул',
  interests: ['Төөрсөн', 'Үрчлэх', 'Буруу'],
  password: 'Muur2026!',
  confirm: 'Muur2026!',
};

describe('validators', () => {
  test('хоосон болон буруу утгад алдааны мессеж буцаана', () => {
    expect(Auth.validators.username('')).toMatch(/оруулна/);
    expect(Auth.validators.username('a b')).toMatch(/3–20/);
    expect(Auth.validators.email(undefined)).toMatch(/оруулна/);
    expect(Auth.validators.email('bad')).toMatch(/буруу/);
    expect(Auth.validators.phone('123')).toMatch(/8 оронтой/);
    expect(Auth.validators.password('short')).toMatch(/8 тэмдэгт/);
    expect(Auth.validators.password('abcdefgh')).toMatch(/тоо/);
    expect(Auth.validators.confirm('a', 'b')).toMatch(/тохирохгүй/);
  });

  test('зөв утгад хоосон мөр буцаана, зайг тайрна', () => {
    expect(Auth.validators.username('  bolor_1 ')).toBe('');
    expect(Auth.validators.email(' a@b.mn ')).toBe('');
    expect(Auth.validators.phone('')).toBe('');
    expect(Auth.validators.phone('99 11 2233')).toBe('');
    expect(Auth.validators.password('Muur2026')).toBe('');
    expect(Auth.validators.confirm('x', 'x')).toBe('');
  });
});

describe('deviceLabel ба passwordStrength', () => {
  test('төхөөрөмж, хөтчийг танина', () => {
    expect(Auth.deviceLabel(undefined)).toBe('Компьютер · Хөтөч');
    expect(Auth.deviceLabel('Mozilla/5.0 (iPhone) Version/17.0 Mobile Safari/604.1')).toBe('Утас · Safari');
    expect(Auth.deviceLabel('Mozilla/5.0 (Windows NT 10.0) Chrome/120.0 Safari/537.36 Edg/120.0')).toBe('Компьютер · Edge');
    expect(Auth.deviceLabel('Mozilla/5.0 (iPad) Firefox/120.0')).toBe('Таблет · Firefox');
  });

  test('нууц үгийн хүчийг 0–4 оноогоор үнэлнэ', () => {
    expect(Auth.passwordStrength('')).toBe(0);
    expect(Auth.passwordStrength('abc')).toBe(1);
    expect(Auth.passwordStrength('Muur2026!')).toBe(4);
  });
});

describe('createStore', () => {
  test('бүртгэлд нууц үгийг хэшлэж, өгөгдлийг цэвэрлэнэ', async () => {
    const { store } = makeStore();
    const res = await store.register(validUser);
    expect(res.ok).toBe(true);
    expect(res.user.email).toBe('bolor@mail.mn');
    expect(res.user.phone).toBe('99112233');
    expect(res.user.interests).toEqual(['Төөрсөн', 'Үрчлэх']);
    expect(res.user.password).not.toContain('Muur2026');
    expect(res.user.password).toMatch(/^[0-9a-f]{64}$/);
  });

  test('давхардсан нэр, имэйлийг татгалзана', async () => {
    const { store } = makeStore();
    await store.register(validUser);
    const res = await store.register({ ...validUser, username: 'BOLOR', email: 'bolor@mail.mn' });
    expect(res.ok).toBe(false);
    expect(Object.keys(res.errors).sort()).toEqual(['email', 'username']);
  });

  test('нэр эсвэл имэйлээр нэвтэрч, гарч болно', async () => {
    const { store } = makeStore();
    await store.register(validUser);
    expect((await store.login('BOLOR@mail.mn', 'Muur2026!')).ok).toBe(true);
    expect(store.currentUser().username).toBe('bolor');
    store.logout();
    expect(store.currentUser()).toBeNull();
    expect((await store.login('bolor', 'Muur2026!', { remember: false })).ok).toBe(true);
  });

  test('5 удаа буруу оруулбал 60 секунд түгжинэ', async () => {
    const { store, advance } = makeStore();
    await store.register(validUser);
    for (let i = 0; i < 4; i += 1) {
      const res = await store.login('bolor', 'wrong');
      expect(res).toEqual({ ok: false, reason: 'invalid', remaining: 4 - i });
    }
    expect(await store.login('bolor', 'wrong')).toEqual({ ok: false, reason: 'locked', retryIn: 60 });
    expect((await store.login('bolor', 'Muur2026!')).reason).toBe('locked');
    advance(Auth.LOCK_MS + 1);
    expect((await store.login('bolor', 'Muur2026!')).ok).toBe(true);
  });

  test('нэвтрэлтийн түүх ба профайл засвар', async () => {
    const { store } = makeStore();
    const { user } = await store.register(validUser);
    await store.login('bolor', 'bad', { device: 'Утас · Safari' });
    await store.login('bolor', 'Muur2026!', { device: 'Компьютер · Chrome' });
    const history = store.historyFor('BOLOR');
    expect(history.map((h) => h.success)).toEqual([true, false]);
    expect(history[1].device).toBe('Утас · Safari');

    expect(store.updateProfile(user.id, { phone: '12' }).ok).toBe(false);
    const updated = store.updateProfile(user.id, { phone: '8800 1122', location: 'Марс', interests: ['Олдсон'] });
    expect(updated.user).toMatchObject({ phone: '88001122', location: '', interests: ['Олдсон'] });
  });

  test('нууц үг солих ба бүртгэл устгах', async () => {
    const { store } = makeStore();
    const { user } = await store.register(validUser);
    expect((await store.changePassword(user.id, 'wrong', 'Nohoi2027', 'Nohoi2027')).errors.current).toBeTruthy();
    expect((await store.changePassword(user.id, 'Muur2026!', 'Muur2026!', 'Muur2026!')).errors.next).toBeTruthy();
    expect((await store.changePassword(user.id, 'Muur2026!', 'Nohoi2027', 'Nohoi2027')).ok).toBe(true);
    expect((await store.login('bolor', 'Muur2026!')).ok).toBe(false);
    expect((await store.login('bolor', 'Nohoi2027')).ok).toBe(true);

    expect(store.deleteUser(user.id)).toBe(true);
    expect(store.findUser('bolor')).toBeNull();
    expect(store.currentUser()).toBeNull();
    expect(store.historyFor('bolor')).toEqual([]);
  });

  test('эвдэрсэн JSON эсвэл хаалттай storage-д унахгүй', async () => {
    const broken = memoryStorage();
    broken.setItem(Auth.KEYS.users, '{not json');
    const store = Auth.createStore({ local: broken, session: memoryStorage() });
    expect(store.findUser('bolor')).toBeNull();

    const fallback = Auth.createStore();
    expect((await fallback.register(validUser)).ok).toBe(true);
  });
});
