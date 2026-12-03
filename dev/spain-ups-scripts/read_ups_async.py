import asyncio
from pysnmp.hlapi.v3arch.asyncio import *


async def leer_oid(ip, oid):
    # Use get_cmd (snake_case) and await it
    errorIndication, errorStatus, errorIndex, varBinds = await get_cmd(
        SnmpEngine(),
        CommunityData("public", mpModel=0),  # mpModel=0 for SNMPv1, 1 for v2c
        await UdpTransportTarget.create((ip, 161)),
        ContextData(),
        ObjectType(ObjectIdentity(oid)),
    )

    if errorIndication or errorStatus:
        print(f"Error en {oid}: {errorIndication or errorStatus}")
        return None

    return varBinds[0][1]


async def main():
    ip = "10.2.20.79"

    # We await each call because leer_oid is now asynchronous
    v_in = await leer_oid(ip, "1.3.6.1.2.1.33.1.3.3.1.3.1")
    v_out = await leer_oid(ip, "1.3.6.1.2.1.33.1.4.4.1.2.1")
    carga = await leer_oid(ip, "1.3.6.1.2.1.33.1.4.4.1.5.1")
    bat = await leer_oid(ip, "1.3.6.1.2.1.33.1.2.4.0")
    source_current = await leer_oid(ip, "1.3.6.1.2.1.33.1.4.1.0")  # 3=Red, 4=Batería, 5=Bypass

    print(f"Voltaje entrada: {v_in}")
    print(f"Voltaje salida: {v_out}")
    print(f"Carga: {carga}")
    print(f"Batería (%): {bat}")
    print(f"Fuente Actual: {source_current}")


# Start the asyncio event loop
if __name__ == "__main__":
    asyncio.run(main())
