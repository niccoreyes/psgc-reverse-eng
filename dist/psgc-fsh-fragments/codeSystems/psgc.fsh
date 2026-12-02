CodeSystem: PSGC
Id: PSGC
Title: "Philippine Standard Geographic Code (PSGC)"
Description: "The PSGC is a systematic classification and coding of geographic areas in the country based on the four well-established hierarchical levels of geographical-political subdivisions of the country, namely, region, province, city or municipality, and barangay. (Fragment: a sample of the complete CodeSystem published separately.)"
* insert ShareableCodeSystem
* ^url = "https://psa.gov.ph/classification/psgc"
* ^version = "3Q-2026"
* ^date = "2026-09-30"
* ^publisher = "Philippine Statistics Authority (PSA)"
* ^copyright = "Acknowledgement of the Philippine Statistics Authority (PSA) as the source. The PSGC is being distributed without warranty of any kind, either expressed or implied. The responsibility for the interpretation and use of the PSGC lies with the user. In no event shall the Philippine Statistics Authority be liable for damages arising from its use."
* ^caseSensitive = true
* ^content = #fragment
* ^hierarchyMeaning = #part-of
* ^experimental = true
* ^property[0].code = #geographicLevel
* ^property[0].description = "PSA 'Geographic Level' (Reg, Prov, City, Mun, SubMun, Bgy)."
* ^property[0].type = #string
* ^property[1].code = #notSelectable
* ^property[1].uri = "http://hl7.org/fhir/concept-properties#notSelectable"
* ^property[1].type = #boolean

* #0000000000 "Philippine Standard Geographic Code" "The Philippines as a whole: the single top concept of the PSGC hierarchy, whose children are the regions. Grouping concept only, not a PSA-published geographic code; not selectable for data entry."
  * ^property[0].code = #notSelectable
  * ^property[0].valueBoolean = true
  * #0100000000 "Region I (Ilocos Region)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0102800000 "Ilocos Norte"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0102801000 "Adams"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0102801001 "Adams"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0102802000 "Bacarra"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0102802001 "Bani"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
        * #0102802002 "Buyon"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
        * #0102802003 "Cabaruan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
        * #0102802004 "Cabulalaan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
        * #0102802005 "Cabusligan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0102803000 "Badoc"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102804000 "Bangui"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102805000 "City of Batac"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0102806000 "Burgos"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102807000 "Carasi"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102808000 "Currimao"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102809000 "Dingras"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102810000 "Dumalneg"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102811000 "Banna"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
      * #0102812000 "City of Laoag"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0102813000 "Marcos"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
    * #0102900000 "Ilocos Sur"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0102901000 "Alilem"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0102901001 "Alilem Daya"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0102906000 "City of Candon"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0102934000 "City of Vigan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0103300000 "La Union"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0103314000 "City of San Fernando"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0105500000 "Pangasinan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0105503000 "City of Alaminos"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0105518000 "City of Dagupan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0105532000 "City of San Carlos"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0105546000 "City of Urdaneta"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
  * #0200000000 "Region II (Cagayan Valley)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0200900000 "Batanes"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0200901000 "Basco"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0200901001 "Ihubok II"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0201500000 "Cagayan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0201501000 "Abulug"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0201501001 "Alinunu"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0201529000 "Tuguegarao City"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0203100000 "Isabela"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0203108000 "City of Cauayan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0203114000 "City of Ilagan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0203135000 "City of Santiago"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
  * #0300000000 "Region III (Central Luzon)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0300800000 "Bataan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0300801000 "Abucay"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0300801001 "Bangkal"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0300803000 "City of Balanga"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0301400000 "Bulacan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0301401000 "Angat"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0301401001 "Banaban"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0301403000 "City of Baliwag"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0301410000 "City of Malolos"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0301412000 "City of Meycauayan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0301420000 "City of San Jose Del Monte"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0304900000 "Nueva Ecija"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0304903000 "City of Cabanatuan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0304908000 "City of Gapan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0304917000 "Science City of Muñoz"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0304919000 "City of Palayan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0304926000 "San Jose City"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0305400000 "Pampanga"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0305409000 "Mabalacat City"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0305416000 "City of San Fernando"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0306900000 "Tarlac"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0306916000 "City of Tarlac"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0330100000 "City of Angeles"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "City"
    * #0331400000 "City of Olongapo"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "City"
  * #0400000000 "Region IV-A (CALABARZON)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0401000000 "Batangas"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0401001000 "Agoncillo"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0401001001 "Adia"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
      * #0401005000 "Batangas City"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0401007000 "City of Calaca"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0401014000 "City of Lipa"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0401028000 "City of Sto. Tomas"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
      * #0401031000 "City of Tanauan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
    * #0402100000 "Cavite"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0402101000 "Alfonso"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0402101001 "Amuyong"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0403400000 "Laguna"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
    * #0405600000 "Quezon"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
    * #0405800000 "Rizal"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
  * #0500000000 "Region V (Bicol Region)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0500500000 "Albay"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0500501000 "Bacacay"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0500501001 "Baclayon"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0501600000 "Camarines Norte"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0501601000 "Basud"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0501601001 "Angas"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #0600000000 "Region VI (Western Visayas)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0600400000 "Aklan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0600401000 "Altavas"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0600401001 "Cabangila"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0600600000 "Antique"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0600601000 "Anini-Y"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0600601001 "Bayo Grande"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #0700000000 "Region VII (Central Visayas)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0701200000 "Bohol"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0701201000 "Alburquerque"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0701201001 "Bahi"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0702200000 "Cebu"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0702201000 "Alcantara"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0702201001 "Cabadiangan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #0800000000 "Region VIII (Eastern Visayas)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0802600000 "Eastern Samar"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0802601000 "Arteche"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0802601001 "Aguinaldo"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0803700000 "Leyte"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0803701000 "Abuyog"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0803701001 "Alangilan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #0900000000 "Region IX (Zamboanga Peninsula)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #0906600000 "Sulu"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0906601000 "Indanan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #0906601001 "Adjid"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #0907200000 "Zamboanga del Norte"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #0907201000 "City of Dapitan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
        * #0907201001 "Aliguay"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1000000000 "Region X (Northern Mindanao)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1001300000 "Bukidnon"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1001301000 "Baungon"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1001301001 "Balintad"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1001800000 "Camiguin"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1001801000 "Catarman"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1001801001 "Alga"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1100000000 "Region XI (Davao Region)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1102300000 "Davao del Norte"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1102301000 "Asuncion"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1102301004 "Binancian"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1102400000 "Davao del Sur"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1102401000 "Bansalan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1102401001 "Alegre"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1200000000 "Region XII (SOCCSKSARGEN)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1204700000 "Cotabato"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1204701000 "Alamada"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1204701001 "Bao"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1206300000 "South Cotabato"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1206302000 "Banga"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1206302002 "Benitez"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1300000000 "National Capital Region (NCR)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1380100000 "City of Caloocan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "City"
      * #1380100001 "Barangay 1"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Bgy"
    * #1380200000 "City of Las Piñas"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "City"
    * #1380600000 "City of Manila"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "City"
      * #1380601000 "Tondo I/II"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380602000 "Binondo"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380603000 "Quiapo"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380604000 "San Nicolas"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380605000 "Santa Cruz"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380606000 "Sampaloc"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380607000 "San Miguel"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380608000 "Ermita"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380609000 "Intramuros"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380610000 "Malate"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380611000 "Paco"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380612000 "Pandacan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380613000 "Port Area"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
      * #1380614000 "Santa Ana"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "SubMun"
  * #1400000000 "Cordillera Administrative Region (CAR)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1400100000 "Abra"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1400101000 "Bangued"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1400101001 "Agtangao"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1401100000 "Benguet"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1401101000 "Atok"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1401101001 "Abiang"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1402700000 "Ifugao"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
    * #1403200000 "Kalinga"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
    * #1404400000 "Mountain Province"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
    * #1408100000 "Apayao"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
  * #1600000000 "Region XIII (Caraga)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1600200000 "Agusan del Norte"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1600201000 "Buenavista"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1600201001 "Abilan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1600300000 "Agusan del Sur"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1600301000 "City of Bayugan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
        * #1600301001 "Calaitan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1700000000 "MIMAROPA Region"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1704000000 "Marinduque"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1704001000 "Boac"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1704001001 "Agot"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1705100000 "Occidental Mindoro"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1705101000 "Abra De Ilog"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1705101001 "Balao"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1800000000 "Negros Island Region (NIR)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1804500000 "Negros Occidental"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1804502000 "City of Bago"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
        * #1804502001 "Abuanan"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1804600000 "Negros Oriental"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1804601000 "Amlan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1804601001 "Bio-os"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
  * #1900000000 "Bangsamoro Autonomous Region In Muslim Mindanao (BARMM)"
    * ^property[0].code = #geographicLevel
    * ^property[0].valueString = "Reg"
    * #1900700000 "Basilan"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1900702000 "City of Lamitan"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "City"
        * #1900702001 "Arco"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
    * #1903600000 "Lanao del Sur"
      * ^property[0].code = #geographicLevel
      * ^property[0].valueString = "Prov"
      * #1903601000 "Bacolod-Kalawi"
        * ^property[0].code = #geographicLevel
        * ^property[0].valueString = "Mun"
        * #1903601001 "Ampao"
          * ^property[0].code = #geographicLevel
          * ^property[0].valueString = "Bgy"
