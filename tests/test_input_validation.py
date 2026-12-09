import unittest

from business.catalog_service import valid_id
from business.exceptions import NotFoundError
from domain.exceptions import ValidationError
from domain.package import Departure, Package
from domain.phone import ContactPhone
from domain.reservation import Passenger, Reservation
from domain.user import User
from domain.validation import clean_description, clean_name, clean_text


class PhoneTest(unittest.TestCase):
    def test_chile_needs_exactly_nine_digits(self):
        self.assertEqual(str(ContactPhone("CL", "912345678")), "+56 912345678")
        for number in ("91234567", "9123456789", "56912345678", "+56912345678",
                       "9 1234 5678", "9-1234-5678", "", "０９１２３４５６７", "٩١٢٣٤٥٦٧٨"):
            with self.subTest(number=number), self.assertRaises(ValidationError):
                ContactPhone("CL", number)

    def test_other_countries_use_their_own_length(self):
        self.assertEqual(str(ContactPhone("AR", "1123456789")), "+54 1123456789")
        self.assertEqual(str(ContactPhone("UY", "98123456")), "+598 98123456")
        self.assertEqual(str(ContactPhone("ES", "612345678")), "+34 612345678")
        for country, number in (("AR", "112345678"), ("UY", "981234567"), ("US", "212555012")):
            with self.subTest(country=country), self.assertRaises(ValidationError):
                ContactPhone(country, number)

    def test_country_must_be_in_the_list_and_number_cannot_start_with_zero(self):
        for country in ("", "XX", "56", None):
            with self.subTest(country=country), self.assertRaises(ValidationError):
                ContactPhone(country, "912345678")
        with self.assertRaises(ValidationError):
            ContactPhone("CL", "012345678")

    def test_reservation_requires_a_contact_phone(self):
        with self.assertRaises(ValidationError):
            Reservation(1, 1000, [Passenger("Ana Rojas", "111111111")], None)


class NumberInputTest(unittest.TestCase):
    def test_ids_accept_only_plain_digits(self):
        self.assertEqual(valid_id(" 7 "), 7)
        for value in ("1_0", "+5", "٣", "²", "7.0", "-1", "0", "", None):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                valid_id(value)

    def test_huge_id_is_not_found_instead_of_crashing(self):
        with self.assertRaises(NotFoundError):
            valid_id("99999999999999999999")

    def test_price_accepts_plain_or_grouped_pesos_only(self):
        for value, expected in (("450000", 450000), ("450.000", 450000), ("$450.000", 450000),
                                ("1.000.000", 1000000)):
            with self.subTest(value=value):
                self.assertEqual(Package._valid_price(value), expected)
        for value in ("1.5", "12.34.5", "45.0000", "²", "٣٠٠", "4 50000", "0", "-5"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                Package._valid_price(value)

    def test_slots_accept_only_plain_digits(self):
        for value in ("²", "٣", "+3", "3.0"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                Departure(1, "01-02-2027", "05-02-2027", value)

    def test_dates_accept_only_the_two_documented_formats(self):
        self.assertEqual(Departure.parse_date("15-03-2027", "fecha").isoformat(), "2027-03-15")
        self.assertEqual(Departure.parse_date("2027-03-15", "fecha").isoformat(), "2027-03-15")
        for value in ("20270315", "2027-W11-1", "١٥-٠٣-٢٠٢٧", "15-3-2027", "31-02-2027",
                      "0001-01-01", "15/03/2027"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                Departure.parse_date(value, "fecha")


class TextInputTest(unittest.TestCase):
    def test_names_need_letters_not_only_symbols(self):
        for value in ("Torres del Paine", "O'Higgins", "Ana-María", "Sta. Rosa", "Ñuñoa"):
            with self.subTest(value=value):
                self.assertEqual(clean_text(value, "nombre", 60), value)
        for value in ("...", "-'-", "' '", "--Ana", "Ana--María", "Ana 3", "<b>Ana</b>"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                clean_text(value, "nombre", 60)

    def test_full_name_needs_first_and_last_name(self):
        self.assertEqual(clean_name("Ana Rojas", "nombre completo"), "Ana Rojas")
        for value in ("Ana", "a b", "Ana R."):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                clean_name(value, "nombre completo")

    def test_email_rejects_malformed_addresses(self):
        self.assertEqual(User.normalize_email(" Ana.Rojas@Correo.cl "), "ana.rojas@correo.cl")
        for value in (".a@b.co", "a..b@c.com", "a.@b.com", "a@-b.com", "a@b..com",
                      "a@b.c0m", "a@b", "a b@c.com", "a@b.com."):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                User.normalize_email(value)

    def test_description_keeps_line_breaks_but_rejects_control_characters(self):
        self.assertEqual(clean_description("Día 1.\nDía 2.", 500), "Día 1.\nDía 2.")
        self.assertIsNone(clean_description("   ", 500))
        for value in ("Texto\x00oculto", "Campana\x07", "x" * 501):
            with self.subTest(value=value[:10]), self.assertRaises(ValidationError):
                clean_description(value, 500)


if __name__ == "__main__":
    unittest.main()
