const { formatPetListingPrice } = require('./petListingPrice');

describe('formatPetListingPrice', () => {
  test('formats a finite sale price in Mongolian tögrög', () => {
    const formatted = new Intl.NumberFormat('mn-MN').format(350000);

    expect(formatPetListingPrice('sale', 350000)).toBe(`${formatted} ₮`);
  });

  test.each([0, -0])('displays %s as a zero sale price', (price) => {
    expect(formatPetListingPrice('sale', price)).toBe('0 ₮');
  });

  test.each(['adoption', 'unknown', undefined])(
    'hides prices for listing type %s',
    (listingType) => {
      expect(formatPetListingPrice(listingType, 200)).toBeNull();
    },
  );

  test.each([-1, NaN, Infinity, -Infinity, '350000', '', null, undefined, true])(
    'hides invalid sale price %s instead of coercing it',
    (price) => {
      expect(formatPetListingPrice('sale', price)).toBeNull();
    },
  );
});
