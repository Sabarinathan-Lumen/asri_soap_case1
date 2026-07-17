from lxml import etree


class WSSEService:

    @staticmethod
    def create_security_header(username):

        security = etree.Element(
            "{http://schemas.xmlsoap.org/ws/2002/12/secext}Security"
        )

        username_token = etree.SubElement(
            security,
            "{http://schemas.xmlsoap.org/ws/2002/12/secext}UsernameToken"
        )

        username_element = etree.SubElement(
            username_token,
            "{http://schemas.xmlsoap.org/ws/2002/12/secext}Username"
        )

        username_element.text = username

        return security