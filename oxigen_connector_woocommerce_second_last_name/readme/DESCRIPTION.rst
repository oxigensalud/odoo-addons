This module extends the WooCommerce connector for a shop whose checkout asks for
the buyer's two last names in two fields. WooCommerce has one field only, so an
order carries the second last name apart, in its meta data
(``_billing_second_last_name``). When the connector imports the order, this
module joins it to the last name of the billing details: the customer and the
invoice address that the import creates get the whole name.

* A second last name without a letter is left out. The checkout requires it, so
  a buyer who has none types a dash, a dot or another sign.
* A second last name that the last name already ends with is not repeated. The
  checkout fills in the last name saved in the buyer's account, which may
  already be both. Two equal last names are both kept ("García" and "García",
  "San Martín" and "Martín").
