'use strict';

const byId = id => document.getElementById(id);
const editor = byId('editor');
const notice = byId('notice');
const filters = byId('filters');
const kinds = { adoption: 'Үрчлүүлэх', lost: 'Алга болсон', found: 'Олдсон' };
const statuses = { open: 'Нээлттэй', adopted: 'Үрчлэгдсэн', resolved: 'Эзэнд нь өгсөн',
  pending: 'Хүлээгдэж буй', approved: 'Зөвшөөрсөн', rejected: 'Татгалзсан' };
let state = { user: null, listings: [], applications: [], comments: [] };

function node(tag, text, attributes = {}) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  return element;
}

function button(text, handler, danger = false) {
  const element = node('button', text, { type: 'button' });
  if (danger) element.className = 'danger';
  element.addEventListener('click', handler);
  return element;
}

async function request(path, data) {
  const options = data === undefined ? {} : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
  };
  const response = await fetch('/api/' + path, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

async function load() {
  state = await request('state');
  renderAccount();
  renderListings();
  renderApplications();
}

async function save(path, data) {
  notice.textContent = '';
  await request(path, data);
  editor.close();
  await load();
  notice.textContent = 'Өөрчлөлт хадгалагдлаа.';
}

function action(text, path, id, confirmation) {
  return button(text, async () => {
    if (confirmation && !window.confirm(confirmation)) return;
    try {
      await save(path, { id });
    } catch (error) {
      notice.textContent = error.message;
    }
  }, text.includes('Устгах'));
}

function edit(title, submit, build) {
  byId('editor-title').textContent = title;
  const form = node('form');
  const errorBox = node('p', '', { role: 'alert' });
  const saveButton = node('button', 'Хадгалах', { type: 'submit' });
  build(form);
  form.append(saveButton, button('Болих', () => editor.close()), errorBox);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    saveButton.disabled = true;
    errorBox.textContent = '';
    try {
      await submit(Object.fromEntries(new FormData(form)));
    } catch (error) {
      errorBox.textContent = error.message;
    } finally {
      saveButton.disabled = false;
    }
  });
  byId('editor-body').replaceChildren(form);
  editor.showModal();
}

function input(parent, label, name, attributes = {}, value = '', tag = 'input') {
  const field = node(tag, undefined, { name, ...attributes });
  if (attributes.type !== 'file') field.value = value ?? '';
  const wrapper = node('label', label);
  wrapper.append(field);
  parent.append(wrapper);
  return field;
}

function authenticate(register) {
  edit(register ? 'Бүртгүүлэх' : 'Нэвтрэх', data => save(register ? 'register' : 'login', data), form => {
    if (register) input(form, 'Нэр', 'name', { required: '', maxlength: 100, autocomplete: 'name' });
    input(form, 'И-мэйл', 'email', { type: 'email', required: '', autocomplete: 'email' });
    const password = input(form, 'Нууц үг', 'password', { type: 'password', required: '',
      maxlength: 128, autocomplete: register ? 'new-password' : 'current-password' });
    if (register) password.minLength = 10;
  });
}

function readPhoto(file) {
  if (file.size > 1_000_000 || !['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) {
    throw new Error('1 МБ хүртэлх JPEG, PNG эсвэл WebP зураг сонгоно уу.');
  }
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('Зургийг уншиж чадсангүй.'));
    reader.readAsDataURL(file);
  });
}

function listingEditor(kind, listing = {}) {
  edit(kinds[kind] + ' зар', async data => {
    data.kind = kind;
    data.age = data.age === '' ? null : Number(data.age);
    data.photo = data.photo.size ? await readPhoto(data.photo) : '';
    if (listing.id) data.id = listing.id;
    await save(listing.id ? 'listings/edit' : 'listings/create', data);
  }, form => {
    const adoption = kind === 'adoption';
    input(form, 'Амьтны нэр эсвэл гарчиг', 'name', { required: '', maxlength: 100 }, listing.name);
    input(form, 'Амьтны төрөл', 'species', { required: '', maxlength: 50 }, listing.species);
    const age = input(form, 'Нас (сар)', 'age', { type: 'number', min: 0, max: 1200 }, listing.age);
    const breed = input(form, 'Үүлдэр', 'breed', { maxlength: 100 }, listing.breed);
    const health = input(form, 'Эрүүл мэнд', 'health', { maxlength: 1000 }, listing.health, 'textarea');
    age.required = breed.required = health.required = adoption;
    input(form, 'Байршил', 'location', { required: '', maxlength: 150 }, listing.location);
    if (!adoption) input(form, 'Алга болсон эсвэл олдсон огноо', 'event_date',
      { type: 'date', required: '' }, listing.event_date);
    const contact = input(form, 'Холбоо барих (нийтэд харагдана)', 'contact', { maxlength: 150 }, listing.contact);
    contact.required = !adoption;
    input(form, 'Тайлбар', 'description', { maxlength: 2000 }, listing.description, 'textarea');
    const photo = input(form, 'Зураг (1 МБ хүртэл)', 'photo', { type: 'file',
      accept: 'image/png,image/jpeg,image/webp' });
    photo.required = !listing.id;
  });
}

function messageEditor(title, endpoint, id, message = '', maximum = 1500) {
  edit(title, data => save(endpoint, { id, ...data }), form => {
    input(form, 'Мэдээлэл', 'message', { required: '', maxlength: maximum }, message, 'textarea');
  });
}

function renderAccount() {
  byId('account').textContent = state.user
    ? state.user.name + (state.user.admin ? ' · Администратор' : '') : '';
  const tools = byId('account-tools');
  tools.className = 'actions';
  if (state.user) {
    tools.replaceChildren(...Object.entries(kinds).map(([kind, label]) =>
      button(label + ' зар нэмэх', () => listingEditor(kind))), action('Гарах', 'logout'));
  } else {
    tools.replaceChildren(button('Нэвтрэх', () => authenticate(false)),
      button('Бүртгүүлэх', () => authenticate(true)));
  }
}

function listingCard(listing, comments) {
  const owner = state.user?.id === listing.owner;
  const open = listing.status === 'open';
  const adoption = listing.kind === 'adoption';
  const card = node('article');
  const actions = node('div', undefined, { class: 'actions' });
  card.append(node('img', undefined, { src: listing.photo, alt: listing.name, loading: 'lazy' }),
    node('h3', listing.name), node('p', kinds[listing.kind] + ' · ' + statuses[listing.status]),
    node('p', [listing.species, listing.breed, listing.age === null ? '' : listing.age + ' сар',
      listing.location, listing.event_date].filter(Boolean).join(' · ')),
    node('p', 'Зар оруулсан: ' + listing.owner_name));
  for (const value of [listing.health && 'Эрүүл мэнд: ' + listing.health, listing.description,
    listing.contact && 'Холбоо барих: ' + listing.contact]) {
    if (value) card.append(node('p', value));
  }
  if (owner) {
    actions.append(button('Засах', () => listingEditor(listing.kind, listing)));
    if (open) actions.append(action(adoption ? 'Үрчлэгдсэн болгох' : 'Эзэнд нь өгсөн гэж хаах',
      'listings/close', listing.id, 'Зарыг хаах уу?'));
  }
  if (owner || state.user?.admin) {
    actions.append(action('Устгах', 'listings/delete', listing.id, 'Зар болон холбоотой мэдээллийг устгах уу?'));
  }
  if (state.user && open && adoption && !owner &&
      !state.applications.some(item => item.listing === listing.id)) {
    actions.append(button('Үрчлүүлэх хүсэлт илгээх', () =>
      messageEditor('Үрчлүүлэх хүсэлт', 'listings/apply', listing.id)));
  }
  if (!adoption) {
    if (comments.length) {
      const thread = node('details');
      thread.append(node('summary', 'Сэтгэгдэл (' + comments.length + ')'),
        ...comments.map(comment => node('p', comment.author + ': ' + comment.message)));
      card.append(thread);
    }
    if (state.user && open) actions.append(button('Сэтгэгдэл бичих', () =>
      messageEditor('Сэтгэгдэл', 'listings/comment', listing.id, '', 1000)));
  }
  card.append(actions);
  return card;
}

function renderListings() {
  const { kind, species, location, minAge, maxAge, status } = Object.fromEntries(new FormData(filters));
  const listings = state.listings.map(listing => ({ ...listing, type: listing.species, listingType: listing.kind }));
  const visible = globalThis.PetFilters.filterPets(listings, {
    type: species, location, minAge, maxAge, listingType: kind,
  }).filter(listing => !status || (status === 'open') === (listing.status === 'open'));
  byId('listings').replaceChildren(...(visible.length ? visible.map(listing =>
    listingCard(listing, state.comments.filter(comment => comment.listing === listing.id))) :
    [node('p', 'Тохирох зар алга.')]));
}

function renderApplications() {
  const section = byId('applications');
  section.replaceChildren();
  if (!state.user) return;
  section.append(node('h2', 'Үрчлүүлэх хүсэлтүүд'));
  const cards = node('div', undefined, { class: 'grid' });
  for (const item of state.applications) {
    const incoming = state.user.id === item.owner;
    const card = node('article');
    card.append(node('h3', item.pet), node('p', (incoming ? 'Ирсэн · ' + item.applicant_name :
      'Илгээсэн') + ' · ' + statuses[item.status]), node('p', item.message));
    if (item.status === 'pending') {
      const actions = node('div', undefined, { class: 'actions' });
      if (incoming) {
        actions.append(action('Зөвшөөрөх', 'applications/approve', item.id,
          'Энэ хүсэлтийг зөвшөөрч, бусад хүлээгдэж буй хүсэлтээс татгалзах уу?'),
        action('Татгалзах', 'applications/reject', item.id, 'Хүсэлтээс татгалзах уу?'));
      } else {
        actions.append(button('Засах', () =>
          messageEditor('Хүсэлт засах', 'applications/edit', item.id, item.message)),
        action('Устгах', 'applications/delete', item.id, 'Хүсэлтээ устгах уу?'));
      }
      card.append(actions);
    }
    cards.append(card);
  }
  section.append(state.applications.length ? cards : node('p', 'Хүсэлт хараахан алга.'));
}

filters.addEventListener('input', renderListings);
filters.addEventListener('submit', event => event.preventDefault());
filters.addEventListener('reset', () => window.setTimeout(renderListings));
editor.addEventListener('close', () => byId('editor-body').replaceChildren());
load().catch(() => { notice.textContent = 'Системийн сервертэй холбогдож чадсангүй.'; });
