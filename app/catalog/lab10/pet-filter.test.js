const { createEmptyPetFilters, filterPets } = require('../petFilters');

const samplePets = [
  { id: 1, type: 'Dog', age: 2, location: 'Улаанбаатар', breed: 'Банхар' },
  { id: 2, type: 'Cat', age: 5, location: 'Дархан', breed: 'Монгол муур' },
  { id: 3, type: 'Dog', age: 7, location: 'Улаанбаатар', breed: 'Эрлийз' },
];

describe('Lab 10 unit tests — pet listing filters', () => {
  test('filters by type (AAA)', () => {
    // Arrange
    const pets = samplePets;
    const filters = { type: 'dog' };

    // Act
    const result = filterPets(pets, filters);

    // Assert
    expect(result.map((pet) => pet.id)).toEqual([1, 3]);
  });

  test('filters the inclusive age boundary (AAA edge case)', () => {
    // Arrange
    const pets = samplePets;
    const filters = { minAge: 2, maxAge: 5 };

    // Act
    const result = filterPets(pets, filters);

    // Assert
    expect(result.map((pet) => pet.id)).toEqual([1, 2]);
  });

  test('combines location and breed search (AAA)', () => {
    // Arrange
    const pets = samplePets;
    const filters = { location: 'улаанбаатар', breed: 'бан' };

    // Act
    const result = filterPets(pets, filters);

    // Assert
    expect(result.map((pet) => pet.id)).toEqual([1]);
  });

  test('returns an empty list for non-array input (AAA edge case)', () => {
    // Arrange
    const invalidPets = null;
    const filters = {};

    // Act
    const result = filterPets(invalidPets, filters);

    // Assert
    expect(result).toEqual([]);
  });

  test('resets all filters and returns the unfiltered listings (AAA)', () => {
    // Arrange
    const pets = samplePets;
    const filters = createEmptyPetFilters();

    // Act
    const result = filterPets(pets, filters);

    // Assert
    expect(filters).toEqual({
      type: '', minAge: '', maxAge: '', location: '', breed: '', listingType: '',
    });
    expect(result).toEqual(pets);
  });
});
