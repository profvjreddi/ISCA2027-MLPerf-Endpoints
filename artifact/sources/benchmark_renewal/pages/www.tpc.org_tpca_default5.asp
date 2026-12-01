

<!DOCTYPE html>
<html lang="en" class="nav-no-js">

    <head>
        <meta charset="utf-8">
        <meta http-equiv="X-UA-Compatible" content="IE=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <meta name="description" content="">

        <title>TPC-A Homepage</title>

        <link rel="stylesheet" href="/tpc_common_library/css/tpc_css3.css" />  
		<style>
		    div #main-content {background-image: url("/tpc_common_library/images/obsolete.png");
		    }
		</style>

    </head>

    <body>
    <div class="wrapper-page">
<!--  *************************************************************************************************************************************************************************************-->
	    <div class="wrapper-header">    <!-- BEGIN - wrapper-header -->
	        <div class="header">	    <!-- BEGIN - header -->
                <!-- *****************************************************************************************************************************************************  -->               
<!--                                                                                                                                                        -->               
<!-- tpc_public_header5 - Header for all TPC web-pages (except the TPC Home-Page (the TPC homepage displays a rolling mission statement)                    -->
<!--                                                                                                                                                        -->
<!-- *****************************************************************************************************************************************************  -->               
<!-- Display the TPC banner                                                             -->
    <!-- **********************************************************************************************************************************************-->               
<!--                                                                                                                                               -->               
<!-- tpc_public_header - Common header for all public TPC pages                                                                                    -->
<!--                                                                                                                                               -->
<!-- 2021-02-11 - AEH - Added V3 for TPC-H and V3 for TPC-DS and V2 for TPCx-IOT                                                                  -->
<!-- 2019-11-06 - AEH - Created using https://w3bits.com/css-responsive-nav-menu/                                                                  -->
<!--                                                                                                                                               -->               
<!-- **********************************************************************************************************************************************-->               

<div id="header-banner">
    <a href="/information/who/whoweare5.asp"><img id="tpc-logo-center" src="https://www.tpc.org/tpc_common_library/images/TPC-Header-Image-logo.gif" alt="TPC-header" style="width:100%; height:100%"></a>
</div>
<!-- EOF of tpc_public_header_banner5 *********************************************************************************************************************-->               

<!-- Display the TPC Top navigation bar                                                 -->

        <!-- **********************************************************************************************************************************************-->
<!--                                                                                                                                               -->
<!-- tpc_public_header - Common header for all public TPC pages (except all Advanced Sorts)                                                                                    -->
<!--                                                                                                                                               -->
<!-- 2021-02-11 - AEH - Added V3 for TPC-H and V3 for TPC-DS and V2 for TPCx-IOT                                                                  -->
<!-- 2019-11-06 - AEH - Created using https://w3bits.com/css-responsive-nav-menu/                                                                  -->
<!--                                                                                                                                               -->
<!-- **********************************************************************************************************************************************-->

<nav id="menu">
        <label for="tm" id="toggle-menu">Navigation <span class="drop-icon">▾</span></label>
        <input type="checkbox" id="tm">
        <ul class="main-menu cf">


                <!--********************************************************************************************************************************************** -->
                <!--    Home -->
                <!--********************************************************************************************************************************************** -->
                <li class="no_underline"><a href="https://www.tpc.org/default5.asp">&nbsp;&nbsp;Home&nbsp;&nbsp;</a>
                </li>

                <!--********************************************************************************************************************************************** -->
                <!--    About the TPC -->
                <!--********************************************************************************************************************************************** -->
                <li><a href="#" class="no_underline">About&nbsp;<span class="drop-icon">▾&nbsp;&nbsp;</span></a><label
                                title="Toggle Drop-down" class="drop-icon" for="sm0">▾</label>
                        <input type="checkbox" id="sm0">
                        <ul class="sub-menu">
                                <li><a href="https://www.tpc.org/information/who/whoweare5.asp">Who We Are</a></li>
                                <li><a href="https://www.tpc.org/information/about/history5.asp">History</a></li>
                                <li><a href="https://www.tpc.org/information/about/contact5.asp">Contact Us</a></li>
                                <li><a href="https://www.tpc.org/information/about/mailinglist_signup5.asp">Stay
                                                Connected</a></li>
                                <li><a href="https://www.tpc.org/information/about/join5.asp">Join The TPC</a></li>
                        </ul>
                </li>

                <!--********************************************************************************************************************************************** -->
                <!--    Results -->
                <!--********************************************************************************************************************************************** -->
                <li><a href="https://www.tpc.org/information/benchmarks5.asp">Benchmarks/Results&nbsp;<span
                                        class="drop-icon">▾</span></a><label title="Toggle Drop-down" class="drop-icon"
                                for="sm3">▾</label>
                        <input type="checkbox" id="sm3">
                        <ul class="sub-menu">
                                <!--********************************************************************************************************************************************** -->
                                <!--    Transaction Processing -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="https://www.tpc.org/tpc-bm-categories/oltp5.asp">Transaction
                                                Processing<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm4">▾</label>
                                        <input type="checkbox" id="sm4">
                                        <ul class="sub-menu">
                                                <!-- TPC-C -->
                                                <li><a href="https://www.tpc.org/tpcc/default5.asp">TPC-C<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm5">▾</label>
                                                        <input type="checkbox" id="sm5">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcc/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_perf_results5.asp?resulttype=all">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm6">▾</label>
                                                                        <input type="checkbox" id="sm6">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_perf_results5.asp?resulttype=all">By
                                                                                                Performance<span
                                                                                                        class="drop-icon">▸</span></a><label
                                                                                                title="Toggle Drop-down"
                                                                                                class="drop-icon"
                                                                                                for="sm7">▾</label>
                                                                                        <input type="checkbox" id="sm7">
                                                                                        <ul class="sub-menu">
                                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_perf_results5.asp?resulttype=all">Cluster
                                                                                                                and
                                                                                                                Non-Cluster</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_perf_results5.asp?resulttype=cluster">Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_perf_results5.asp?resulttype=noncluster">Non-Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                        </ul>
                                                                                </li>
                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_price_perf_results5.asp?resulttype=all">By
                                                                                                Price/Performance<span
                                                                                                        class="drop-icon">▸</span></a><label
                                                                                                title="Toggle Drop-down"
                                                                                                class="drop-icon"
                                                                                                for="sm8">▾</label>
                                                                                        <input type="checkbox" id="sm8">
                                                                                        <ul class="sub-menu">
                                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_price_perf_results5.asp?resulttype=all">Cluster
                                                                                                                and
                                                                                                                Non-Cluster</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_price_perf_results5.asp?resulttype=cluster">Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_price_perf_results5.asp?resulttype=noncluster">Non-Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                        </ul>
                                                                                </li>
                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_energy_results5.asp">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_last_ten_results5.asp">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_results5.asp">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm9">▾</label>
                                                                        <input type="checkbox" id="sm9">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_results5.asp">By
                                                                                                Performance</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_results5.asp?orderby=hardware">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_results5.asp?orderby=dbms">By
                                                                                                DB-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_advanced_sort5.asp">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>

                                                <!-- TPC-E -->
                                                <li><a href="https://www.tpc.org/tpce/default5.asp">TPC-E<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm10">▾</label>
                                                        <input type="checkbox" id="sm10">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpce/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_perf_results5.asp?resulttype=all">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm11">▾</label>
                                                                        <input type="checkbox" id="sm11">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_perf_results5.asp?resulttype=all">By
                                                                                                Performance</a></li>
                                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_price_perf_results5.asp?resulttype=all">By
                                                                                                Price/Performance</a>
                                                                                </li>
                                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_energy_results5.asp?resulttype=all">By
                                                                                                Watts/Performance</a>
                                                                                </li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_last_ten_results5.asp">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_results5.asp">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm12">▾</label>
                                                                        <input type="checkbox" id="sm12">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_results5.asp">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_results5.asp?orderby=hardware">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_results5.asp?orderby=dbms">By
                                                                                                DB-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpce/results/tpce_advanced_sort5.asp">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>
                                        </ul>
                                </li>

                                <!--********************************************************************************************************************************************** -->
                                <!--    Decision Support -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="https://www.tpc.org/tpc-bm-categories/decision-support5.asp">Decision
                                                Support<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm13-2">▾</label>
                                        <input type="checkbox" id="sm13-2">
                                        <ul class="sub-menu">
                                                <!-- TPC-H V3 -->
                                                <li><a href="https://www.tpc.org/tpch/default5.asp">TPC-H<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm14">▾</label>
                                                        <input type="checkbox" id="sm14">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpch/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_perf_results5.asp?resulttype=all&version=4">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm15">▾</label>
                                                                        <input type="checkbox" id="sm15">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_perf_results5.asp?resulttype=all&version=4">By
                                                                                                Performance<span
                                                                                                        class="drop-icon">▸</span></a><label
                                                                                                title="Toggle Drop-down"
                                                                                                class="drop-icon"
                                                                                                for="sm16">▾</label>
                                                                                        <input type="checkbox"
                                                                                                id="sm16">
                                                                                        <ul class="sub-menu">
                                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_perf_results5.asp?resulttype=all&version=4">Cluster
                                                                                                                and
                                                                                                                Non-Cluster</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_perf_results5.asp?resulttype=cluster&version=4">Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_perf_results5.asp?resulttype=noncluster&version=4">Non-Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                        </ul>
                                                                                </li>
                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_price_perf_results5.asp?resulttype=all&version=4">By
                                                                                                Price/Performance<span
                                                                                                        class="drop-icon">▸</span></a><label
                                                                                                title="Toggle Drop-down"
                                                                                                class="drop-icon"
                                                                                                for="sm17">▾</label>
                                                                                        <input type="checkbox"
                                                                                                id="sm17">
                                                                                        <ul class="sub-menu">
                                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_price_perf_results5.asp?resulttype=all&version=4">Cluster
                                                                                                                and
                                                                                                                Non-Cluster</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_price_perf_results5.asp?resulttype=cluster&version=4">Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_price_perf_results5.asp?resulttype=noncluster&version=4">Non-Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                        </ul>
                                                                                </li>
                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_energy_results5.asp?version=4">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_last_ten_results5.asp?version=4">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_results5.asp?version=4">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm18">▾</label>
                                                                        <input type="checkbox" id="sm18">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_results5.asp?version=4">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_results5.asp?orderby=hardware&version=4">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_results5.asp?orderby=dbms&version=4">By
                                                                                                DB-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpch/results/tpch_advanced_sort_V35.asp?version=4">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>

                                                <!-- TPC-DS V3 -->
                                                <li><a href="https://www.tpc.org/tpcds/default5.asp">TPC-DS<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm19">▾</label>
                                                        <input type="checkbox" id="sm19">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcds/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_perf_results5.asp?resulttype=all&version=4">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm20">▾</label>
                                                                        <input type="checkbox" id="sm20">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_perf_results5.asp?resulttype=all&version=4">By
                                                                                                Performance<span
                                                                                                        class="drop-icon">▸</span></a><label
                                                                                                title="Toggle Drop-down"
                                                                                                class="drop-icon"
                                                                                                for="sm21">▾</label>
                                                                                        <input type="checkbox"
                                                                                                id="sm21">
                                                                                        <ul class="sub-menu">
                                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_perf_results5.asp?resulttype=all&version=4">Cluster
                                                                                                                and
                                                                                                                Non-Cluster</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_perf_results5.asp?resulttype=cluster&version=4">Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_perf_results5.asp?resulttype=noncluster&version=4">Non-Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                        </ul>
                                                                                </li>
                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_price_perf_results5.asp?resulttype=all&version=4">By
                                                                                                Price/Performance<span
                                                                                                        class="drop-icon">▸</span></a><label
                                                                                                title="Toggle Drop-down"
                                                                                                class="drop-icon"
                                                                                                for="sm22">▾</label>
                                                                                        <input type="checkbox"
                                                                                                id="sm22">
                                                                                        <ul class="sub-menu">
                                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_price_perf_results5.asp?resulttype=all&version=4">Cluster
                                                                                                                and<br>Non-Cluster</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_price_perf_results5.asp?resulttype=cluster&version=4">Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_price_perf_results5.asp?resulttype=noncluster&version=4">Non-Cluster
                                                                                                                Only</a>
                                                                                                </li>
                                                                                        </ul>
                                                                                </li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_last_ten_results5.asp?version=4">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_results5.asp?version=4">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm23">▾</label>
                                                                        <input type="checkbox" id="sm23">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_results5.asp?version=4">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_results5.asp?orderby=hardware&version=4">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_results5.asp?orderby=dbms&version=4">By
                                                                                                DB-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_advanced_sort_V35.asp?version=4">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>

                                                <!-- TPC-DI -->
                                                <li><a href="https://www.tpc.org/tpcdi/default5.asp">TPC-DI<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm231">▾</label>
                                                        <input type="checkbox" id="sm231">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcdi/default5.asp">Description</a>
                                                                </li>
                                                        </ul>
                                                </li>
                                        </ul>
                                </li>

                                <!--********************************************************************************************************************************************** -->
                                <!--    Virtualization -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="#">Virtualization<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm23a">▾</label>
                                        <input type="checkbox" id="sm23a">
                                        <ul class="sub-menu">

                                                <!-- TPCx-V -->
                                                <li><a href="https://www.tpc.org/tpcx-v/default5.asp">TPCx-V<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm32">▾</label>
                                                        <input type="checkbox" id="Checkbox4">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-v/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_perf_results5.asp">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm33">▾</label>
                                                                        <input type="checkbox" id="Checkbox5">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_perf_results5.asp">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_price_perf_results5.asp">By
                                                                                                Price/Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_energy_results5.asp">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_last_ten_results5.asp">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_results5.asp">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm34">▾</label>
                                                                        <input type="checkbox" id="Checkbox6">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_results5.asp">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_results5.asp?orderby=hardware">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_results5.asp?orderby=VIRTUALIZATION_SW">By
                                                                                                Virtualization
                                                                                                SW-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_advanced_sort5.asp">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>

                                                <!-- TPCx-HCI -->
                                                <li><a href="https://www.tpc.org/tpcx-hci/default5.asp">TPCx-HCI<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm341">▾</label>
                                                        <input type="checkbox" id="sm341">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-hci/default5.asp">Description</a>
                                                                </li>
                                                        </ul>
                                                </li>
                                        </ul>
                                </li>

                                <!--********************************************************************************************************************************************** -->
                                <!--    Big Data -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="#">Big Data<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm25">▾</label>
                                        <input type="checkbox" id="sm25">
                                        <ul class="sub-menu">

                                                <!-- TPCx-HS (V2)-->
                                                <li><a href="https://www.tpc.org/tpcx-hs/default5.asp">TPCx-HS<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm29">▾</label>
                                                        <input type="checkbox" id="sm29">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-hs/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_perf_results5.asp?version=2">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm30">▾</label>
                                                                        <input type="checkbox" id="sm30">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_perf_results5.asp?version=2">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_price_perf_results5.asp?version=2">By
                                                                                                Price/Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_energy_results5.asp?version=2">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_last_ten_results5.asp?version=2">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?version=2">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm31">▾</label>
                                                                        <input type="checkbox" id="sm31">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?version=2">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?orderby=hardware&amp;version=2">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?orderby=dbms&version=2">By
                                                                                                Data Processing Software
                                                                                                Platform Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_advanced_sort_V25.asp?version=2">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>

                                                <!-- TPCx-BB -->
                                                <li><a href="https://www.tpc.org/tpcx-bb/default5.asp">TPCx-BB<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm32">▾</label>
                                                        <input type="checkbox" id="sm32">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-bb/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_perf_results5.asp">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm33">▾</label>
                                                                        <input type="checkbox" id="sm33">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_perf_results5.asp">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_price_perf_results5.asp">By
                                                                                                Price/Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_energy_results5.asp">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_last_ten_results5.asp">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_results5.asp">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm34">▾</label>
                                                                        <input type="checkbox" id="sm34">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_results5.asp">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_results5.asp?orderby=hardware">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_results5.asp?orderby=dbms">By
                                                                                                Apache Hadoop Compatible
                                                                                                SW-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_advanced_sort5.asp">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>
                                        </ul>
                                </li>

                                <!--********************************************************************************************************************************************** -->
                                <!--    IoT -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="#">Internet of Things<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm35-1">▾</label>
                                        <input type="checkbox" id="sm35-1">
                                        <ul class="sub-menu">

                                                <!-- TPCx-IoT V2 -->
                                                <li><a href="https://www.tpc.org/tpcx-iot/default5.asp">TPCx-IoT<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm36">▾</label>
                                                        <input type="checkbox" id="sm36">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-iot/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_perf_results5.asp?version=2">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm37">▾</label>
                                                                        <input type="checkbox" id="sm37">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_perf_results5.asp?version=2">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_price_perf_results5.asp?version=2">By
                                                                                                Price/Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_energy_results5.asp?version=2">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_last_ten_results5.asp?version=2">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_results5.asp?version=2">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon" for="sm38">▾</label>
                                                                        <input type="checkbox" id="sm38">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_results5.asp?version=2">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_results5.asp?orderby=hardware&version=2">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_results5.asp?orderby=dbms&version=2">By
                                                                                                DB-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_advanced_sort_V25.asp?version=2">Advanced
                                                                                Sort</a></li>
                                                        </ul>
                                                </li>
                                        </ul>
                                </li>

                                <!--********************************************************************************************************************************************** -->
                                <!--    AI -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="#">Artificial Intelligence<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm35-ai">▾</label>
                                        <input type="checkbox" id="sm35-ai">
                                        <ul class="sub-menu">
                                                <!-- TPCx-AI -->
                                                <li><a href="https://www.tpc.org/tpcx-ai/default5.asp">TPCX-AI
                                                                Version 1<span class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm36-ai">▾</label>
                                                        <input type="checkbox" id="sm36-ai">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-ai/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_perf_results5.asp?version=1">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon"
                                                                                for="sm37-ai">▾</label>
                                                                        <input type="checkbox" id="sm37-ai">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_perf_results5.asp?version=1">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_price_perf_results5.asp?version=1">By
                                                                                                Price/Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_energy_results5.asp?version=1">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_last_ten_results5.asp?version=1">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?version=1">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon"
                                                                                for="sm38-ai">▾</label>
                                                                        <input type="checkbox" id="sm38-ai">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?version=1">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?orderby=hardware&version=1">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?orderby=dbms&version=1">By
                                                                                                Apache Hadoop Compatible
                                                                                                SW-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_advanced_sort15.asp">Advanced
                                                                                Sort V1</a></li>
                                                        </ul>
                                                </li>

                                                <li><a href="https://www.tpc.org/tpcx-ai/default5.asp">TPCX-AI
                                                                Version 2<span class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm362-ai">▾</label>
                                                        <input type="checkbox" id="sm362-ai">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcx-ai/default5.asp">Description</a>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_perf_results5.asp?version=2">Top
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon"
                                                                                for="sm372-ai">▾</label>
                                                                        <input type="checkbox" id="sm372-ai">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_perf_results5.asp?version=2">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_price_perf_results5.asp?version=2">By
                                                                                                Price/Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_energy_results5.asp?version=2">By
                                                                                                Watts/Perf.</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_last_ten_results5.asp?version=2">Most
                                                                                Recent Published</a></li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?version=2">All
                                                                                Results<span
                                                                                        class="drop-icon">▸</span></a><label
                                                                                title="Toggle Drop-down"
                                                                                class="drop-icon"
                                                                                for="sm382-ai">▾</label>
                                                                        <input type="checkbox" id="sm382-ai">
                                                                        <ul class="sub-menu">
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?version=2">By
                                                                                                Perf.</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?orderby=hardware&version=2">By
                                                                                                HW-Vendor</a></li>
                                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_results5.asp?orderby=dbms&version=2">By
                                                                                                Apache Hadoop Compatible
                                                                                                SW-Vendor</a></li>
                                                                        </ul>
                                                                </li>
                                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_advanced_sort25.asp">Advanced
                                                                                Sort V2</a></li>
                                                        </ul>
                                                </li>

                                        </ul>
                                </li>

                                <li>&nbsp;</li>

                                <!-- Common Specifications -->
                                <!--********************************************************************************************************************************************** -->
                                <!--    Common Specifications -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="#">Common Specifications<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm39">▾</label>
                                        <input type="checkbox" id="sm39">
                                        <ul class="sub-menu">
                                                <!-- TPC-Energy -->
                                                <li><a href="https://www.tpc.org/tpc_energy/default5.asp">TPC-Energy</a>
                                                </li>
                                                <!-- TPC-Pricing -->
                                                <li><a href="https://www.tpc.org/pricing/default5.asp">TPC-Pricing</a>
                                                </li>
                                        </ul>
                                </li>

                                <li>&nbsp;</li>


                                <!-- Obsolete Benchmarks -->
                                <!--********************************************************************************************************************************************** -->
                                <!--    Obsolete Benchmarks -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="#">Obsolete Benchmarks <span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm40">▾</label>
                                        <input type="checkbox" id="sm40">
                                        <ul class="sub-menu">
                                                <!-- TPC-A -->
                                                <li><a href="https://www.tpc.org/tpca/default5.asp">TPC-A</a></li>
                                                <!-- TPC-APP -->
                                                <li><a href="https://www.tpc.org/tpc_app/default5.asp">TPC-APP</a>
                                                </li>
                                                <!-- TPC-B -->
                                                <li><a href="https://www.tpc.org/tpcb/default5.asp">TPC-B</a></li>
                                                <!-- TPC-D -->
                                                <li><a href="https://www.tpc.org/tpcd/default5.asp">TPC-D</a></li>
                                                <!-- TPC-R -->
                                                <li><a href="https://www.tpc.org/tpcr/default5.asp">TPC-R</a></li>
                                                <!-- TPC-VMS -->
                                                <li><a href="https://www.tpc.org/tpcvms/default5.asp">TPC-VMS<span
                                                                        class="drop-icon">▸</span></a><label
                                                                title="Toggle Drop-down" class="drop-icon"
                                                                for="sm41">▾</label>
                                                        <input type="checkbox" id="sm41">
                                                        <ul class="sub-menu">
                                                                <li><a href="https://www.tpc.org/tpcvms/default5.asp">TPC-VMS<br>(TPC-E
                                                                                based)</a>
                                                                </li>
                                                        </ul>
                                                </li>

                                                <!-- TPC-W -->
                                                <li><a href="https://www.tpc.org/tpcw/default5.asp">TPC-W</a></li>
                                                <!-- TPCx-HS (V2)-->
                                                <!--                     <li><a href="https://www.tpc.org/tpcx-hs/default5.asp?version=1">TPCx-HS (V1)<span class="drop-icon">▸</span></a><label title="Toggle Drop-down" class="drop-icon" for="sm38">▾</label>
                            <input type="checkbox" id="sm38">
                            <ul class="sub-menu">
                                <li><a href="https://www.tpc.org/tpcx-hs/default5.asp?version=1">Description</a></li>
                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_perf_results5.asp?version=1">Top Results<span class="drop-icon">▸</span></a><label title="Toggle Drop-down" class="drop-icon" for="sm39">▾</label>
                                    <input type="checkbox" id="sm39">
                                    <ul class="sub-menu">
                                        <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_perf_results5.asp?version=1">By Perf.</a></li>
                                        <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_price_perf_results5.asp?version=1">By Price/Perf.</a></li>
                                        <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_energy_results5.asp?version=1">By Watts/Perf.</a></li>
                                    </ul>
                                </li>
                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_last_ten_results5.asp?version=1">Most Recent Published</a></li>
                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?version=1">All Results<span class="drop-icon">▸</span></a><label title="Toggle Drop-down" class="drop-icon" for="sm39-2">▾</label>
                                    <input type="checkbox" id="sm39-2">
                                    <ul class="sub-menu">
                                        <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?version=1">By Perf.</a></li>
                                        <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?orderby=hardware&amp;version=1">By HW-Vendor</a></li>
                                        <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_results5.asp?orderby=dbms&version=1">By Data Processing Software Platform Vendor</a></li>
                                    </ul>
                                </li>
                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_advanced_sort_V25.asp?version=1">Advanced Sort</a></li>
                            </ul>
                        </li>
-->

                                        </ul>
                                </li>

                                <li>&nbsp;</li>

                                <!-- Advanced Sorting -->
                                <!--********************************************************************************************************************************************** -->
                                <!--    Advanced Sorting -->
                                <!--********************************************************************************************************************************************** -->

                                <li><a href="#">Advanced Sorting Options<span class="drop-icon">▸</span></a><label
                                                title="Toggle Drop-down" class="drop-icon" for="sm42">▾</label>
                                        <input type="checkbox" id="sm42">
                                        <ul class="sub-menu">
                                                <li><a href="https://www.tpc.org/tpcc/results/tpcc_advanced_sort5.asp">TPC-C</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpcds/results/tpcds_advanced_sort_V35.asp?version=3">TPC-DS</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpce/results/tpce_advanced_sort5.asp">TPC-E</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpch/results/tpch_advanced_sort_V35.asp?version=3">TPC-H</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_advanced_sort15.asp">TPCx-AI
                                                                -
                                                                Version 1</a></li>
                                                <li><a href="https://www.tpc.org/tpcx-ai/results/tpcxai_advanced_sort25.asp">TPCx-AI
                                                                -
                                                                Version 2</a></li>
                                                <li><a href="https://www.tpc.org/tpcx-bb/results/tpcxbb_advanced_sort5.asp">TPCx-BB</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpcx-hs/results/tpcxhs_advanced_sort_V25.asp?version=2">TPCx-HS</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpcx-iot/results/tpcxiot_advanced_sort_V25.asp?version=2">TPCx-IoT</a>
                                                </li>
                                                <li><a href="https://www.tpc.org/tpcx-v/results/tpcxv_advanced_sort5.asp">TPCx-V</a>
                                                </li>
                                        </ul>
                                </li>

                                <li>&nbsp;</li>

                                <!-- Submission Checklist -->
                                <!--********************************************************************************************************************************************** -->
                                <!--    Submission Checklist -->
                                <!--********************************************************************************************************************************************** -->
                                <li><a href="https://www.tpc.org/information/other/submit_results5.asp">Submission
                                                Checklist</a>
                                </li>

                        </ul>
                </li>

                <!--********************************************************************************************************************************************** -->
                <!--    Downloads -->
                <!--********************************************************************************************************************************************** -->
                <li><a href="https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp">&nbsp;&nbsp;Downloads&nbsp;<span
                                        class="drop-icon">▾&nbsp;&nbsp;</span></a><label title="Toggle Drop-down"
                                class="drop-icon" for="sm43">▾</label>
                        <input type="checkbox" id="sm43">
                        <ul class="sub-menu">
                                <li><a href="https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp">Download
                                                Programs and Specifications</a></li>
                                <li><a href="https://www.tpc.org/information/results_spreadsheet5.asp">Download
                                                Results</a></li>
                        </ul>
                </li>

                <!--********************************************************************************************************************************************** -->
                <!--    TPCTC -->
                <!--********************************************************************************************************************************************** -->
                <li class="current"><a href="https://www.tpc.org/tpctc/default5.asp"
                                class="sf-with-ul">&nbsp;&nbsp;TPCTC&nbsp;&nbsp;</a></li>

                <!--********************************************************************************************************************************************** -->
                <!--    Miscellaneous -->
                <!--********************************************************************************************************************************************** -->
                <li><a href="#" class="no_underline">&nbsp;Miscellaneous&nbsp;<span
                                        class="drop-icon">▾&nbsp;&nbsp;</span></a><label title="Toggle Drop-down"
                                class="drop-icon" for="sm45">▾</label>
                        <input type="checkbox" id="sm45">
                        <ul class="sub-menu">
                                <li><a href="https://www.tpc.org/information/privacy5.asp">Privacy Policy</a></li>
                                <li><a href="https://www.tpc.org/information/about/faq-generic5.asp">TPC FAQ</a>
                                </li>
                                <li><a href="https://www.tpc.org/information/performance_pulse5.asp">Performance
                                                Pulse</a></li>
                                <li><a href="https://www.tpc.org/information/terms_of_service5.asp">Terms of
                                                Service</a></li>
                                <li><a href="https://www.tpc.org/miscellaneous/most_frequently_visited_pages5.asp">Most
                                                Frequent
                                                Visited Pages</a></li>
                        </ul>
                </li>

                <!--********************************************************************************************************************************************** -->
                <!--    Search -->
                <!--********************************************************************************************************************************************** -->
                <li class="current"><a href="https://www.tpc.org/searchengine/TPCSearch.html"
                                class="sf-with-ul">&nbsp;&nbsp;Search&nbsp;&nbsp;</a></li>

                <!--********************************************************************************************************************************************** -->
                <!--    Newsletter -->
                <!--********************************************************************************************************************************************** -->
                <li class="current"><a href="https://www.tpc.org/information/newsletter_page5.asp"
                                class="sf-with-ul">&nbsp;&nbsp;Newsletter&nbsp;&nbsp;</a></li>

                <!--********************************************************************************************************************************************** -->
                <!--    Open Source -->
                <!--********************************************************************************************************************************************** -->
                <li class="current"><a href="https://www.tpc.org/opensource/opensource5.asp"
                                class="sf-with-ul">&nbsp;&nbsp;HammerDB &nbsp;&nbsp;</a></li>


                <!--********************************************************************************************************************************************** -->
                <!--    Member Login -->
                <!--********************************************************************************************************************************************** -->
                <li class="current"><a href="https://www.tpc.org/Members_Only/TPCWiki/doku.php"
                                class="sf-with-ul">&nbsp;&nbsp;Member Login&nbsp;&nbsp;</a></li>

                
        </ul>
</nav>
<!-- EOF of tpc_public_header *********************************************************************************************************************-->
<!-- EOF of tpc_public_header ****************************************************************************************************************************  -->               
	        </div>                      <!-- END - header -->
        </div>                          <!-- END - wrapper-header -->

<!-- Begin Content  -->
 		<div id="main-content" class="main-content">
		<!-- BEGIN CONTENT AREA -->		
        <table>
     	<tr>
		    <td class="h1">TPC-A</td>
        </tr><tr>
			<td class="BenchIntroText">TPC-A measures performance in update-intensive database environments typical in on-line transaction processing applications. (Obsolete as of 6/6/95)<br /><br /></td>
        </tr><tr>
			<td class="BodyText">
				<div class="yellow">Summary</div>
				Issued in November, 1989, the TPC-A benchmark measures performance in update-intensive database environments typical in on-line transaction processing (OLTP) applications. Such environments are characterized by:<br /><br />
				<ul class="squareblk">
					<li>Multiple on-line terminal sessions</li>
					<li>Significant disk input/output</li>
					<li>Moderate system and application execution time</li>
					<li>Transaction integrity</li>
				</ul>
				This benchmark uses a single, simple, update-intensive transaction to load the system tested. Thus the workload is intended to reflect an OLTP application, but does not reflect the entire range of OLTP requirements typically characterized by multiple transaction types of varying complexities. The single transaction type provides a simple, repeatable unit of work, and is designed to exercise the key components of an OLTP system.<br /><br />
				The TPC-A benchmark measures how many transactions per second a system can perform when driven from multiple terminals. While TPC-A does not specify the number of terminals, it does require companies to scale (raise or lower) the number of terminals according to the throughput or tps rating. TPC-A can be run in a wide area or local area network configuration, with the performance described by the two metrics "TPC-A local Throughput" and "TPC-A wide Throughput," measured in transactions per second (tps). These two metrics are different and cannot be compared. The TPC-A benchmark specification requires that all companies fully disclose the details of their benchmark run, their system configuration and its cost (including 5 years maintenance cost).<br /><br />
			</td>
		</tr>
		<!-- END SUMMARY -->
		<!-- BEGIN OVERVIEW -->
		<tr>
			<td class="BodyText">
				<div class="yellow">Detailed Description</div>
				TPC Benchmark A exercises the system components necessary to perform tasks associated with that class of on-line transaction processing (OLTP) environments emphasizing update-intensive database services. Such environments are characterized by:<br /><br />
				<ul class="squareblk">
					<li>Multiple on-line terminal sessions</li>
					<li>Significant disk input/output</li>
					<li>Moderate system and application execution time</li>
					<li>Transaction integrity</li>
				</ul>
				This benchmark uses terminology and metrics which are similar to other benchmarks, originated by the TPC and others. Such similarity in terminology does not in any way imply that results are comparable to benchmarks other than TPC Benchmark A.<br /><br />
				The metrics used in TPC-A are throughput as measured in transactions per second (tps), subject to a response time constraint; and the associated price-per-tps. Comparison of price/performance results disclosed in one country may not be meaningful in another country because of pricing and product differences.<br /><br />
				The throughput metric is "tpsA". TPC-A can be run in a wide area or local area network configuration. No distinction is made between results for wide area and local area configurations.<br /><br />
				This benchmark uses a single, simple, update-intensive transaction to load the system under test (SUT). Thus the workload is intended to reflect an OLTP application, but does not reflect the entire range of OLTP requirements typically characterized by multiple transaction types of varying complexities. The single transaction type provides a simple, repeatable unit of work, and is designed to exercise the key components of an OLTP system.<br /><br />
				The extent to which a customer can achieve the results reported by a vendor is highly dependent on how closely TPC-A approximates the customer application. Relative performance of systems derived from TPC-A do not necessarily hold for other workloads or environments. Extrapolations to unlike environments are not recommended.<br /><br />
				A full disclosure report of the implementation details must be made available along with the reported results.<br /><br />
				Benchmark results are highly dependent upon workload, specific application requirements, and system design and implementation. Relative system performance will vary as a result of these and other factors. Therefore TPC-A should not be used as a substitute for specific customer application benchmarking when critical capacity planning and/or product evaluation decisions are contemplated.<br /><br />
			</td>
		</tr>
		<!-- END OVERVIEW -->
		</table>
		<!-- END CONTENT AREA -->
 		</div>

        <!-- BEGIN - wrapper-footer -->
	    <div class="wrapper-footer">
            <div class="footer">
                    <div class="wrapper-footer">
<!--
        <span class="thin-yellow-line"><img class="thin-yellow-line" src="https://www.tpc.org/tpc_common_library/images/nav_lines.gif" alt=""></span>
        -->
        <div class="w3c_cert">
            <!-- *******************************************************************************************************************************-->
<!-- TPC Standard Certifications for HTML5 and CSS3                                                                                 -->
<!--                                                                                                                                --> 
<!-- 2014-02-07 AEH Created                                                                                                         -->
<!-- *******************************************************************************************************************************-->
<!-- BEGIN W3C Certification -->
    <span class="w3c_cert" title="Note: W3C may report errors or warnings on some of the new features used">
        <span>
            <a href="https://validator.w3.org/check?uri=referer">        <img class="socialmedia" src="https://www.tpc.org/tpc_common_library/images/html5-logo.png"    alt="Valid HTML5"></a>
        </span>
        <span>
            <a href="https://jigsaw.w3.org/css-validator/check/referer"> <img class="socialmedia" src="https://www.tpc.org/tpc_common_library/images/css3-logo.png"     alt="Valid CSS3"> </a>
        </span>
    </span>
<!-- END W3C Certification -->
        </div>

        <div class="copyright">
            Copyright&#160;&#169; 1988-2026&#160;TPC. All rights reserved. Web-Design and Maintenance by: <a class="footer_link" href="http://www.parrishtas.com" target="new">Parrish TAS</a>
        </div>

        <div class="social_networks">
<!--            <span class="socialmedia_r">
                <a href="https://www.youtube.com/channel/UCRv3WH2z7VPBhs01YJJlEyg" title="YouTube"><img class="socialmedia_r" src="https://www.tpc.org/tpc_common_library/images/youtube-logo.png" alt="YouTube"></a>&#160;&#160;&#160;
            </span>
-->
<span class="socialmedia">
                <a href="mailto:info@tpc.org" title="Email"> <img class="socialmedia_r" src="https://www.tpc.org/tpc_common_library/images/email-logo.png" alt="Email"></a>&#160;&#160;&#160;
            </span>   
<span class="socialmedia">
                <a href="https://wa.me/14155616272" title="Whatsapp"> <img class="socialmedia_r" src="https://www.tpc.org/tpc_common_library/images/whatsapp-logo.png" alt="Whatsapp"></a>&#160;&#160;&#160;
            </span>            
<span class="socialmedia">
                <a href="https://www.facebook.com/TPCbenchmarks/" title="Facebook"> <img class="socialmedia_r" src="https://www.tpc.org/tpc_common_library/images/facebook-logo.png" alt="Facebook"></a>&#160;&#160;&#160;
            </span>
<span class="socialmedia">
                <a href="https://www.linkedin.com/company/tpcbenchmarks/" title="LinkedIn"><img class="socialmedia_r" src="https://www.tpc.org/tpc_common_library/images/linkedin-logo.png" alt="LinkedIn"></a>&#160;&#160;&#160;
            </span>
<span class="socialmedia">
                <a href="https://twitter.com/TPCBenchmarks" title="Twitter"><img class="socialmedia_r" src="https://www.tpc.org/tpc_common_library/images/x-logo.jpg" alt="Twitter"></a>&#160;&#160;&#160;
            </span>
        </div>  
    
    </div>
		    </div>                                  <!-- END - footer               -->
	    </div>                                      <!-- END - wrapper-footer       -->    

        <!-- *******************************************************************************************************************************-->
<!-- TPC Goolge Analytics                                                                                                           -->
<!--                                                                                                                                --> 
<!-- 2014-02-07 AEH Created                                                                                                         -->
<!-- *******************************************************************************************************************************-->
<!-- BEGIN Google Analytics for andreas.hotea@gmail.com -->
<script>
    var gaJsHost = (("https:" == document.location.protocol) ? "https://ssl." : "http://www.");
    document.write(unescape("%3Cscript src='" + gaJsHost + "google-analytics.com/ga.js' type='text/javascript'%3E%3C/script%3E"));
</script>

<script>
    try {
        var pageTracker = _gat._getTracker("UA-9119652-12");
        pageTracker._trackPageview();
    }
    catch (err) { }
</script>
<!-- END Google Analytics -->    
    </div>   <!-- wrapper-page -->
    </body>
</html>
<!-- EOF   -->