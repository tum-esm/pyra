from pysnmp.hlapi import *


def leer_oid(ip, oid):
    iterator = getCmd(
        SnmpEngine(),
        CommunityData("public"),
        UdpTransportTarget((ip, 161)),
        ContextData(),
        ObjectType(ObjectIdentity(oid)),
    )

    errorIndication, errorStatus, errorIndex, varBinds = next(iterator)

    if errorIndication or errorStatus:
        return None

    return varBinds[0][1]


ip = "10.2.20.79"

print("Voltaje entrada:", leer_oid(ip, "1.3.6.1.2.1.33.1.3.3.0"))
print("Voltaje salida:", leer_oid(ip, "1.3.6.1.2.1.33.1.4.4.1.2.1"))
print("Carga:", leer_oid(ip, "1.3.6.1.2.1.33.1.4.4.1.5.1"))
print("Batería (%):", leer_oid(ip, "1.3.6.1.2.1.33.1.2.4.0"))
