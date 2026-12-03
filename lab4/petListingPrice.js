const tugrikFormatter = new Intl.NumberFormat('mn-MN');

function formatPetListingPrice(listingType, price) {
  if (listingType !== 'sale' || !Number.isFinite(price) || price < 0) {
    return null;
  }

  return `${tugrikFormatter.format(price === 0 ? 0 : price)} ₮`;
}

const petListingPrice = { formatPetListingPrice };

if (typeof module === 'object' && module.exports) {
  module.exports = petListingPrice;
} else {
  globalThis.PetListingPrice = petListingPrice;
}
