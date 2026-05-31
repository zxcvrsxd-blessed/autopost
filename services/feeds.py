from xml.dom import minidom
from xml.etree.ElementTree import Element, SubElement, tostring


def pretty_xml(root: Element) -> str:
    rough = tostring(root, encoding="utf-8")
    return minidom.parseString(rough).toprettyxml(indent="  ")


def build_public_image_url(public_base_url: str, image_path: str) -> str:
    return public_base_url.rstrip("/") + image_path


def build_avito_feed(listings, public_base_url: str) -> str:
    """
    Стартовый XML для Авито.
    Важно: финальные поля зависят от категории и требований Авито Автозагрузки.
    """
    root = Element("Ads")
    root.set("formatVersion", "3")
    root.set("target", "Avito.ru")

    for listing in listings:
        ad = SubElement(root, "Ad")
        SubElement(ad, "Id").text = f"local-{listing.id}"
        SubElement(ad, "Category").text = listing.avito_category or "Личные вещи"
        SubElement(ad, "Title").text = listing.title
        SubElement(ad, "Description").text = listing.description
        SubElement(ad, "Price").text = str(listing.price)
        SubElement(ad, "Address").text = listing.address
        SubElement(ad, "ContactPhone").text = listing.phone
        SubElement(ad, "Condition").text = listing.condition

        images_node = SubElement(ad, "Images")
        for image in listing.images:
            image_node = SubElement(images_node, "Image")
            image_node.set("url", build_public_image_url(public_base_url, image.image_path))

    return pretty_xml(root)


def build_kufar_feed(listings, public_base_url: str) -> str:
    """
    Стартовый XML/KML-подобный фид для Куфара.
    Важно: финальные названия полей и коды категорий нужно сверить с инструкцией Куфара.
    """
    root = Element("uedb")
    records = SubElement(root, "records")

    for listing in listings:
        record = SubElement(records, "record")
        SubElement(record, "unid").text = f"local-{listing.id}"
        SubElement(record, "subject").text = listing.title
        SubElement(record, "body").text = listing.description
        SubElement(record, "price").text = str(listing.price)
        SubElement(record, "currency").text = listing.currency
        SubElement(record, "region").text = listing.kufar_region or listing.city
        SubElement(record, "category").text = listing.kufar_category or "default-category"
        SubElement(record, "phone").text = listing.phone

        images_node = SubElement(record, "images")
        for image in listing.images:
            SubElement(images_node, "image").text = build_public_image_url(public_base_url, image.image_path)

    return pretty_xml(root)
